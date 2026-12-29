using Npgsql;

namespace ToyBox.Api.Data;

/// <summary>Persistent, shared, fail-closed quota for the public demo.</summary>
public sealed class ToyDesignQuota(string connectionString)
{
    public const int Limit = 10;

    public async Task InitializeAsync(CancellationToken token)
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(token);
        // This is a dedicated table. Never reset attempts during application startup.
        await using var command = new NpgsqlCommand("""
            CREATE TABLE IF NOT EXISTS toy_design_demo_quota (
                id integer PRIMARY KEY CHECK (id = 1),
                attempts integer NOT NULL CHECK (attempts >= 0 AND attempts <= 10)
            );
            INSERT INTO toy_design_demo_quota (id, attempts)
                VALUES (1, 0) ON CONFLICT (id) DO NOTHING;
            """, connection);
        await command.ExecuteNonQueryAsync(token);
    }

    public async Task<int> GetRemainingAsync(CancellationToken token)
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(token);
        await using var command = new NpgsqlCommand(
            "SELECT 10 - attempts FROM toy_design_demo_quota WHERE id = 1", connection);
        return await command.ExecuteScalarAsync(token) is int remaining ? remaining : 0;
    }

    // PostgreSQL locks the row during UPDATE, so simultaneous instances cannot overspend the quota.
    public async Task<int?> TryReserveAsync(CancellationToken token)
    {
        await using var connection = new NpgsqlConnection(connectionString);
        await connection.OpenAsync(token);
        await using var command = new NpgsqlCommand("""
            UPDATE toy_design_demo_quota SET attempts = attempts + 1
            WHERE id = 1 AND attempts < 10 RETURNING 10 - attempts
            """, connection);
        return await command.ExecuteScalarAsync(token) is int remaining ? remaining : null;
    }
}
