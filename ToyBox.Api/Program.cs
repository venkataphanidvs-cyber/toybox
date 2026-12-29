using ToyBox.Api.Data;
using Microsoft.EntityFrameworkCore;
using Microsoft.AspNetCore.StaticFiles;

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

    // Render handles HTTPS at its edge. Our same-origin frontend has no CORS dependency.
    var contentTypes = new FileExtensionContentTypeProvider();
    contentTypes.Mappings[".glb"] = "model/gltf-binary";
    app.UseDefaultFiles();
    app.UseStaticFiles(new StaticFileOptions { ContentTypeProvider = contentTypes });
}

app.MapGet("/healthz", () => Results.Ok("healthy"));

app.MapGet("/api/products", async (ToyBoxDbContext db) =>
    await db.Products.AsNoTracking().OrderBy(product => product.Id).ToListAsync())
    .WithName("GetProducts");

app.Run();
