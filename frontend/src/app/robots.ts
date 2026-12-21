import type { MetadataRoute } from 'next';

export default function robots(): MetadataRoute.Robots {
  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL || 'http://localhost:3000';
  return {
    rules: [
      {
        userAgent: '*',
        allow: ['/', '/public-verify', '/upload', '/login', '/register'],
        disallow: [
          '/admin',
          '/admin/',
          '/issuer',
          '/search',
          '/dashboard',
          '/history',
          '/ocr-preview',
          '/verification/',
          '/api/',
        ],
      },
    ],
    sitemap: `${siteUrl}/sitemap.xml`,
  };
}
