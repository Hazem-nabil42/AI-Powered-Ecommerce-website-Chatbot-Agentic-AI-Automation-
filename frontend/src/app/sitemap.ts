import { MetadataRoute } from 'next';
import { catalogApi } from '@/lib/api';

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const baseUrl = process.env.NEXT_PUBLIC_APP_URL || 'https://dlild.com';

  const sitemaps: MetadataRoute.Sitemap = [
    {
      url: `${baseUrl}`,
      lastModified: new Date(),
      changeFrequency: 'daily',
      priority: 1,
    },
    {
      url: `${baseUrl}/search`,
      lastModified: new Date(),
      changeFrequency: 'hourly',
      priority: 0.8,
    },
  ];

  try {
    const categories = await catalogApi.listCategories().catch(() => []);
    
    categories.forEach((cat) => {
      sitemaps.push({
        url: `${baseUrl}/category/${cat.slug}`,
        lastModified: new Date(),
        changeFrequency: 'daily',
        priority: 0.8,
      });
    });

    // Fetch first page of products (latest deals)
    const productsRes = await catalogApi.listProducts({ page: 1 }).catch(() => null);
    if (productsRes && productsRes.results) {
      productsRes.results.forEach((prod) => {
        sitemaps.push({
          url: `${baseUrl}/product/${prod.id}`,
          lastModified: new Date(prod.updated_at || new Date()),
          changeFrequency: 'hourly',
          priority: 0.7,
        });
      });
    }
  } catch (error) {
    console.error("Error generating sitemap:", error);
  }

  return sitemaps;
}