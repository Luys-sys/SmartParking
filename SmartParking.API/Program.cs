using System.Threading.RateLimiting;
using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Diagnostics;
using Microsoft.EntityFrameworkCore;
using SmartParking.API.Data;
using SmartParking.API.Services;

var builder = WebApplication.CreateBuilder(args);

var preview = new LocalPreview(builder.Configuration);
if (preview.Enabled)
{
    preview.Validate();
    builder.WebHost.ConfigureKestrel(options =>
    {
        options.ListenLocalhost(preview.ApiPort);
        options.ListenLocalhost(preview.PreviewPort);
    });
}
builder.Services.AddSingleton(preview);
builder.Services.AddHttpClient("local-preview", client =>
{
    client.Timeout = TimeSpan.FromSeconds(2);
    client.MaxResponseContentBufferSize = 2_000_000;
}).ConfigurePrimaryHttpMessageHandler(() => new SocketsHttpHandler
{
    AllowAutoRedirect = false,
    UseProxy = false,
    UseCookies = false
});

builder.Services.AddDbContext<ApplicationDbContext>(options =>
    options.UseSqlServer(builder.Configuration.GetConnectionString("DefaultConnection")));

var tokens = new TokenService(builder.Configuration);
builder.Services.AddSingleton(tokens);
builder.Services.AddAuthentication(JwtBearerDefaults.AuthenticationScheme)
    .AddJwtBearer(options =>
    {
        options.MapInboundClaims = false;
        options.IncludeErrorDetails = false;
        options.TokenValidationParameters = tokens.ValidationParameters();
        options.Events = new JwtBearerEvents
        {
            OnTokenValidated = context =>
            {
                var principal = context.Principal;
                if (principal is null || principal.AccountId() == 0 ||
                    principal.FindFirst("role")?.Value is not ("driver" or "provider" or "admin"))
                {
                    context.Fail("Invalid account claims.");
                }

                return Task.CompletedTask;
            }
        };
    });
builder.Services.AddAuthorization(options =>
    options.FallbackPolicy = new AuthorizationPolicyBuilder().RequireAuthenticatedUser().Build());
builder.Services.AddRateLimiter(options =>
{
    options.RejectionStatusCode = StatusCodes.Status429TooManyRequests;
    options.AddPolicy("credentials", context => RateLimitPartition.GetFixedWindowLimiter(
        context.Connection.RemoteIpAddress,
        _ => new FixedWindowRateLimiterOptions
        {
            PermitLimit = 30,
            Window = TimeSpan.FromMinutes(1)
        }));
});

builder.Services.AddCors(options =>
{
    options.AddPolicy("AllowReactApp", policy => policy
        .WithOrigins("http://localhost:5173", "http://localhost:5174")
        .AllowAnyHeader()
        .AllowAnyMethod());
});

builder.Services.AddControllers();
builder.Services.AddProblemDetails();
builder.Services.AddEndpointsApiExplorer();
builder.Services.AddSwaggerGen();

var app = builder.Build();

app.UseExceptionHandler(branch => branch.Run(async context =>
{
    var error = context.Features.Get<IExceptionHandlerFeature>()?.Error;
    var status = error is BadHttpRequestException badRequest
        ? badRequest.StatusCode
        : StatusCodes.Status500InternalServerError;
    context.Response.Headers.CacheControl = "no-store";
    await Results.Problem(statusCode: status).ExecuteAsync(context);
}));

if (app.Environment.IsDevelopment())
{
    app.UseSwagger();
    app.UseSwaggerUI();
}

app.UseHttpsRedirection();
app.UseRouting();
app.Use(async (context, next) =>
{
    var previewPath = context.Request.Path.StartsWithSegments("/api/local-preview", StringComparison.OrdinalIgnoreCase);
    if (previewPath)
        context.Response.Headers.CacheControl = "no-store";
    if ((previewPath && (!preview.Enabled || context.Connection.LocalPort != preview.PreviewPort)) ||
        (preview.Enabled && context.Connection.LocalPort == preview.PreviewPort && !previewPath))
    {
        context.Response.StatusCode = StatusCodes.Status404NotFound;
        return;
    }
    await next();
});
app.UseCors("AllowReactApp");
app.UseRateLimiter();
app.UseAuthentication();
app.UseAuthorization();
app.MapControllers();

app.Run();
