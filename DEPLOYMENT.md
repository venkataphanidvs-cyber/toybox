# ToyBox colleague demo

The production Docker image builds React, packages it under ASP.NET Core's
wwwroot, and serves the UI, 3D assets, and /api/products from one HTTPS URL.
Local development remains Vite on port 5173 and .NET on port 5081.

## Hosting (free demo, not production commerce)

1. Create a new Free Neon PostgreSQL project with a dedicated demo database.
2. Obtain its **direct (not pooled)** connection information. Do not paste
   credentials into chat, the repository, the frontend, or any public file.
3. In Render, create a Free Docker Web Service from this repository's main
   branch after the deployment changes are committed. Select its root Dockerfile.
   Set Health Check Path to /healthz. Port 10000 is used by the container.
4. In the Render service's Environment settings, enter these values privately:
   - ConnectionStrings__ToyBoxDb:
     Host=<Neon direct hostname>;Port=5432;Database=<database>;Username=<role>;Password=<password>;SSL Mode=VerifyFull;Channel Binding=Require;Maximum Pool Size=5
   - Database__MigrateOnStartup: true
   ASP.NET Core reads the connection string from the environment, never the UI.
   Only use the migration toggle with a fresh, dedicated demo database. It
   initializes the schema and four existing sample toys on first boot.
5. Deploy, open the generated HTTPS URL, and verify the four products and each
   View in 3D button. After the first successful deployment, set
   Database__MigrateOnStartup=false; if schema changes later, apply migrations
   deliberately before deploying the updated application.

Notes:
- Render Free web services sleep after 15 minutes of inactivity and can take
  about a minute to start. Neon Free has compute and storage limits.
- Choose free plans and do not add a payment method for this temporary demo.
- The database connection is server-side only; no production or personal data.
- Current cart operates in the browser. There is no real payment checkout.
- To end the demo, delete the dedicated hosting resources when they are no
  longer needed, after saving any demo data worth keeping.

Official documentation:
- https://render.com/docs/free
- https://render.com/docs/docker
- https://neon.com/docs/introduction/plans
- https://neon.com/docs/guides/dotnet-entity-framework
