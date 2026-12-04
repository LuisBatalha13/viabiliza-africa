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
    return [
      {
        source: "/(.*)",
        headers: [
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
