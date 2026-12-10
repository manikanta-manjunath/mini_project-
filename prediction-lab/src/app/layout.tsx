import type { Metadata, Viewport } from 'next';
import './globals.css';

const basePath = process.env.NEXT_PUBLIC_BASE_PATH || '';

export const metadata: Metadata = {
  title: 'Prediction Lab | LITHIO — Battery Recovery',
  description:
    'Interactive hydrometallurgical leaching prediction lab for estimating Li, Co, Ni, and Mn recovery from spent lithium-ion batteries.',
  icons: {
    icon: [
      { url: `${basePath}/icons/favicon-32x32.png`, sizes: '32x32', type: 'image/png' },
      { url: `${basePath}/icons/favicon-16x16.png`, sizes: '16x16', type: 'image/png' },
      { url: `${basePath}/favicon.ico`, type: 'image/x-icon' },
    ],
    apple: [{ url: `${basePath}/icons/apple-touch-icon.png`, sizes: '180x180', type: 'image/png' }],
  },
};

export const viewport: Viewport = {
  colorScheme: 'light dark',
  width: 'device-width',
  initialScale: 1,
};

const THEME_INIT_SCRIPT = `(function(){try{var embed=window.location.search.indexOf('embed=1')!==-1;if(embed){document.documentElement.setAttribute('data-embed','true');}var params=new URLSearchParams(window.location.search);var qTheme=params.get('theme');var saved=window.localStorage.getItem('site-theme');var theme=(qTheme==='dark'||qTheme==='light')?qTheme:((saved==='dark'||saved==='light')?saved:(window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'));document.documentElement.setAttribute('data-theme',theme);document.documentElement.style.colorScheme=theme;}catch(e){}})();`;

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT_SCRIPT }} />
      </head>
      <body>{children}</body>
    </html>
  );
}
