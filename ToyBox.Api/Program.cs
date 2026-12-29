using ToyBox.Api.Data;
using Microsoft.EntityFrameworkCore;
using Microsoft.AspNetCore.StaticFiles;
using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text.Json;
using Npgsql;

var builder = WebApplication.CreateBuilder(args);

// A deployed instance must use its own database, not the laptop's config.
var connectionString = builder.Configuration.GetConnectionString("ToyBoxDb");
if (!builder.Environment.IsDevelopment() &&
    string.IsNullOrWhiteSpace(Environment.GetEnvironmentVariable("ConnectionStrings__ToyBoxDb")))
{
    throw new InvalidOperationException("Set ConnectionStrings__ToyBoxDb in the hosting environment.");
}
if (string.IsNullOrWhiteSpace(connectionString))
{
    throw new InvalidOperationException("A ToyBoxDb connection string is required.");
}

builder.Services.AddDbContext<ToyBoxDbContext>(options =>
    options.UseNpgsql(connectionString));

builder.Services.AddOpenApi();
builder.Services.AddHttpClient("ToyDesign", client => { client.Timeout = TimeSpan.FromSeconds(150); });
builder.Services.AddCors(options =>
{
    options.AddPolicy("ToyBoxCorsPolicy", policy =>
    {
        policy.WithOrigins("http://localhost:5173")
            .AllowAnyHeader()
            .AllowAnyMethod();
    });
});

var app = builder.Build();

if (app.Environment.IsDevelopment())
{
    app.MapOpenApi();
    app.UseCors("ToyBoxCorsPolicy");
    if (!app.Configuration.GetValue<bool>("ToyDesign:ServeLocalStudio"))
        app.UseHttpsRedirection();
}
else
{
    // Opt-in only: bootstrap the dedicated demo database on its first deployment.
    if (app.Configuration.GetValue<bool>("Database:MigrateOnStartup"))
    {
        using var scope = app.Services.CreateScope();
        await scope.ServiceProvider.GetRequiredService<ToyBoxDbContext>().Database.MigrateAsync();
    }

}

if (!app.Environment.IsDevelopment() || app.Configuration.GetValue<bool>("ToyDesign:ServeLocalStudio"))
{
    // Render handles HTTPS at its edge. Local studio is served from a loopback-only launch.
    var contentTypes = new FileExtensionContentTypeProvider();
    contentTypes.Mappings[".glb"] = "model/gltf-binary";
    app.UseDefaultFiles();
    app.UseStaticFiles(new StaticFileOptions { ContentTypeProvider = contentTypes });
}

app.MapGet("/healthz", () => Results.Ok("healthy"));

app.MapGet("/api/products", async (ToyBoxDbContext db) =>
    await db.Products.AsNoTracking().OrderBy(product => product.Id).ToListAsync())
    .WithName("GetProducts");

// Public generation is opt-in and a persistent PostgreSQL quota is reserved before each paid request.
var publicStudio = !app.Environment.IsDevelopment() &&
    app.Configuration.GetValue<bool>("ToyDesign:EnablePublicGeneration");
var publicQuota = new ToyDesignQuota(connectionString);
if (publicStudio)
    await publicQuota.InitializeAsync(CancellationToken.None);

var generationLimit = 0;
var generationLock = new SemaphoreSlim(1, 1);
app.MapGet("/api/toy-design/status", async (HttpContext context, CancellationToken cancellationToken) =>
{
    context.Response.Headers.CacheControl = "no-store";
    if (!publicStudio)
        return Results.Ok(new { enabled = false, remaining = (int?)null });
    try
    {
        var remaining = await publicQuota.GetRemainingAsync(cancellationToken);
        return Results.Ok(new { enabled = !string.IsNullOrWhiteSpace(Environment.GetEnvironmentVariable("OPENAI_API_KEY")), remaining = (int?)remaining });
    }
    catch (NpgsqlException)
    {
        return Results.Json(new { enabled = false, remaining = (int?)null }, statusCode: 503);
    }
});

app.MapPost("/api/toy-design", async (
    ToyDesignRequest request, HttpContext context, IHttpClientFactory clients,
    IConfiguration config, CancellationToken cancellationToken) =>
{
    var apiKey = Environment.GetEnvironmentVariable("OPENAI_API_KEY");
    var localStudio = app.Environment.IsDevelopment() &&
        context.Connection.RemoteIpAddress is { } address && IPAddress.IsLoopback(address) &&
        config.GetValue<bool>("ToyDesign:EnablePaidGeneration");
    if ((!localStudio && !publicStudio) || string.IsNullOrWhiteSpace(apiKey))
        return Results.Json(new { message = "The design studio is ready, but live image generation is not enabled yet." }, statusCode: 503);

    var idea = request.Prompt?.Trim();
    if (string.IsNullOrWhiteSpace(idea) || idea.Length > 400)
        return Results.BadRequest(new { message = "Enter a toy idea of 1–400 characters." });

    if (!await generationLock.WaitAsync(0, cancellationToken))
        return Results.Json(new { message = "One design is already being generated. Please wait." }, statusCode: 429);
    try
    {
        // Reserve before contacting OpenAI; every attempt counts even if the provider fails.
        if (publicStudio)
        {
            var remaining = await publicQuota.TryReserveAsync(cancellationToken);
            context.Response.Headers["X-ToyBox-Remaining"] = (remaining ?? 0).ToString();
            if (remaining is null)
                return Results.Json(new { message = "All 10 shared demo attempts have been used. Thank you for trying ToyBox!" }, statusCode: 429);
        }
        else
        {
            if (generationLimit >= 5)
                return Results.Json(new { message = "The five-generation local test limit has been reached." }, statusCode: 429);
            generationLimit++;
        }
        using var message = new HttpRequestMessage(HttpMethod.Post, "https://api.openai.com/v1/images/generations");
        message.Headers.Authorization = new AuthenticationHeaderValue("Bearer", apiKey);
        message.Content = JsonContent.Create(new
        {
            model = "gpt-image-2.6-flare",
            prompt = "Create a family-friendly fictional toy concept, not a real person. Studio product photograph of a single toy, clean cream background, full figure, no text, no packaging. Toy idea: " + idea,
            size = "1024x1024",
            quality = "low",
            output_format = "png",
            moderation = "auto",
            n = 1
        });

        using var result = await clients.CreateClient("ToyDesign").SendAsync(message, cancellationToken);
        if (!result.IsSuccessStatusCode)
        {
            // Do not expose provider response bodies, user prompts or credentials.
            var code = (int)result.StatusCode;
            if (code == 400 || code == 403)
                return Results.Json(new { message = "The image service declined this request. Try a different original, family-friendly toy idea." }, statusCode: 422);
            if (code == 429)
                return Results.Json(new { message = "Image generation is temporarily limited by the provider." }, statusCode: 429);
            return Results.Json(new { message = "The image service is unavailable right now." }, statusCode: 502);
        }
        using var json = JsonDocument.Parse(await result.Content.ReadAsStringAsync(cancellationToken));
        if (!json.RootElement.TryGetProperty("data", out var data) || data.GetArrayLength() == 0 ||
            !data[0].TryGetProperty("b64_json", out var image) || string.IsNullOrWhiteSpace(image.GetString()))
            return Results.Json(new { message = "The image service did not return an image." }, statusCode: 502);
        return Results.Ok(new { imageBase64 = image.GetString() });
    }
    catch (NpgsqlException)
    {
        return Results.Json(new { message = "The demo quota is unavailable. No new generation can be started." }, statusCode: 503);
    }
    catch (HttpRequestException)
    {
        return Results.Json(new { message = "The image service is unavailable. Please try again later." }, statusCode: 502);
    }
    catch (OperationCanceledException)
    {
        return Results.Json(new { message = "Image generation timed out or was cancelled." }, statusCode: 504);
    }
    catch (JsonException)
    {
        return Results.Json(new { message = "The image service returned an unexpected response." }, statusCode: 502);
    }
    finally
    {
        generationLock.Release();
    }
}).WithName("GenerateToyDesign");

app.Run();

record ToyDesignRequest(string? Prompt);
