export default { async rewrites() { return [{ source: "/api/:p*", destination: (process.env.BACKEND || "http://api:8000") + "/api/:p*" }]; } };
