const DJANGO_API_URL = process.env.DJANGO_API_URL || process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const nextConfig = {
  output: "standalone",
  skipTrailingSlashRedirect: true,
  images: {
    remotePatterns: [
      { protocol: "https", hostname: "m.media-amazon.com" },
      { protocol: "https", hostname: "images-na.ssl-images-amazon.com" },
      { protocol: "https", hostname: "cdn.salla.sa" },
      { protocol: "https", hostname: "cdn.nooncdn.com" },
      { protocol: "https", hostname: "f.nooncdn.com" },
      { protocol: "https", hostname: "placehold.co" },
    ],
  },
  env: {
    NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000",
  },
  async rewrites() {
    return [
      {
        source: "/api/v1/:path*",
        destination: `${DJANGO_API_URL}/api/v1/:path*/`,
      },
      {
        source: "/go/:path*",
        destination: `${DJANGO_API_URL}/go/:path*/`,
      },
    ];
  },
};

export default nextConfig;
