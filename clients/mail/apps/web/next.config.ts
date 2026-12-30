import path from "node:path";
import type { NextConfig } from "next";

// NOTE: Content-Security-Policy is no longer set here.
// It is generated per-request with a cryptographic nonce in middleware.ts.
// The middleware owns all CSP header logic.
const nonCspHeaders = [
  { key: "X-DNS-Prefetch-Control", value: "on" },
  { key: "Strict-Transport-Security", value: "max-age=63072000; includeSubDomains; preload" },
  { key: "X-Frame-Options", value: "SAMEORIGIN" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
];

const nextConfig: NextConfig = {
  output: "standalone",
  poweredByHeader: false,
  cleanDistDir: false,
  transpilePackages: ["@bastionary-mail/core"],
  serverExternalPackages: ["mailparser"],
  turbopack: {
    root: path.join(__dirname, "../.."),
    resolveExtensions: [".ts", ".tsx", ".js", ".jsx", ".json"],
  },
  webpack: (config) => {
    config.resolve = config.resolve ?? {};
    config.resolve.extensionAlias = {
      ...(config.resolve.extensionAlias ?? {}),
      ".js": [".ts", ".tsx", ".js"],
    };
    return config;
  },
  async headers() {
    return [{ source: "/(.*)", headers: nonCspHeaders }];
  },
};

export default nextConfig;
