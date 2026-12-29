# Build the React storefront and package it with the ASP.NET Core API.
FROM node:24-bookworm-slim AS frontend
WORKDIR /src
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY index.html vite.config.js ./
COPY src/ ./src/
COPY public/ ./public/
RUN npm run build

FROM mcr.microsoft.com/dotnet/sdk:10.0 AS backend
WORKDIR /src
COPY ToyBox.Api/ToyBox.Api.csproj ToyBox.Api/
RUN dotnet restore ToyBox.Api/ToyBox.Api.csproj
COPY ToyBox.Api/ ToyBox.Api/
RUN dotnet publish ToyBox.Api/ToyBox.Api.csproj -c Release -o /out --no-restore

FROM mcr.microsoft.com/dotnet/aspnet:10.0 AS runtime
WORKDIR /app
COPY --from=backend /out/ ./
COPY --from=frontend /src/dist/ ./wwwroot/
ENV ASPNETCORE_ENVIRONMENT=Production ASPNETCORE_HTTP_PORTS=10000
EXPOSE 10000
USER $APP_UID
ENTRYPOINT ["dotnet", "ToyBox.Api.dll"]
