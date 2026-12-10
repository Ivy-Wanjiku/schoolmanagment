const API = process.env.API_URL || "http://127.0.0.1:8000";

export default {
  allowedDevOrigins: ["192.168.100.170"],
  async rewrites() {
    if (process.env.VERCEL) return [];
    return [{ source: "/api/:path*", destination: `${API}/api/:path*/` }];
  },
};
