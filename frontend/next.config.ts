import type { NextConfig } from "next";

const backendUrl =
  process.env.BACKEND_URL ||
  "https://api.viabiliza-africa.com";

const nextConfig: NextConfig = {
  // Permite aceder ao Next em desenvolvimento via IP da rede (telemóvel / QR / Túnel)
  devIndicators: false,
  allowedDevOrigins: [
    "www.viabiliza-africa.com",
    "viabiliza-africa.com",
    "app.viabiliza-africa.com",
    "api.viabiliza-africa.com",
    "viabiliza-africa-backend-puce.vercel.app",
    "viabiliza-africa-rose.vercel.app",
    "viabiliza-africa-backend.vercel.app",
    "viabiliza-africa.vercel.app",
    "viabiliza-africa-demo.loca.lt",
    "192.168.0.219",
    "192.168.1.185",
    "192.168.1.105",
    "127.0.0.1",
    "localhost",
  ],
  async headers() {
    const csp = [
      "default-src 'self'",
      "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://accounts.google.com https://apis.google.com https://va.vercel-scripts.com https://unpkg.com",
      "style-src 'self' 'unsafe-inline' https://accounts.google.com https://unpkg.com https://fonts.googleapis.com",
      "img-src 'self' data: blob: https:",
      "media-src 'self' blob: data:",
      "font-src 'self' data: https://fonts.gstatic.com",
      "connect-src 'self' https://api.viabiliza-africa.com https://*.vercel.app https://accounts.google.com https://oauth2.googleapis.com https://www.googleapis.com https://server.arcgisonline.com https://*.tile.openstreetmap.org https://nominatim.openstreetmap.org https://vitals.vercel-insights.com http://127.0.0.1:5000 http://localhost:5000",
      "frame-src 'self' blob: https://accounts.google.com https://www.youtube-nocookie.com",
      "worker-src 'self' blob:",
      "object-src 'none'",
      "base-uri 'self'",
      "form-action 'self'",
      "frame-ancestors 'none'",
    ].join("; ");

    return [
      {
        source: "/(.*)",
        headers: [
          { key: "Content-Security-Policy", value: csp },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=(self)" },
        ],
      },
    ];
  },
  async rewrites() {
    return [
      {
        source: "/api/v1/:path*",
        destination: `${backendUrl}/api/v1/:path*`,
      },
    ];
  },
};

export default nextConfig;
