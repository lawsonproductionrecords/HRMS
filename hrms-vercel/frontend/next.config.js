/** @type {import('next').NextConfig} */
const nextConfig = {
  // Rewrites /api/* calls from the frontend to the FastAPI serverless function
  // In development this proxies to localhost:8000
  // On Vercel, /api/* is handled natively by the Python function
  async rewrites() {
    return process.env.NODE_ENV === "development"
      ? [
          {
            source: "/api/:path*",
            destination: "http://localhost:8000/api/:path*",
          },
        ]
      : [];
  },
  images: {
    remotePatterns: [
      { protocol: "https", hostname: "*.supabase.co" },
    ],
  },
};

module.exports = nextConfig;
