import createNextIntlPlugin from "next-intl/plugin"

const withNextIntl = createNextIntlPlugin("./i18n/request.ts")

/** @type {import('next').NextConfig} */
const nextConfig = {
  typescript: {
    ignoreBuildErrors: true,
  },
  async redirects() {
    return [
      { source: "/user-config", destination: "/settings/general", permanent: false },
      { source: "/settings", destination: "/settings/general", permanent: false },
    ]
  },
  images: {
    unoptimized: true,
  },
  webpack: (config, { dev }) => {
    if (dev) {
      config.watchOptions = {
        poll: 1000,
        aggregateTimeout: 200,
        // 忽略不需要監聽的目錄
        ignored: /node_modules|\.next|\.git/,
        followSymlinks: false, // 不跟踪符號鏈接
      }
    }
    return config
  },

  // Turbopack 專門配置 (Next.js 15+ 的新功能)
  turbopack: {
    // Turbopack 在容器環境中的優化配置
    resolveAlias: {
      // 避免解析深層次的 node_modules
      "@": "./src",
    },
  },
  output: "standalone",
}

export default withNextIntl(nextConfig)
