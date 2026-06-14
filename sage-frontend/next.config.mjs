import createNextIntlPlugin from "next-intl/plugin"

const withNextIntl = createNextIntlPlugin("./src/i18n/request.ts")

/** @type {import('next').NextConfig} */
const nextConfig = {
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

  output: "standalone",
}

export default withNextIntl(nextConfig)
