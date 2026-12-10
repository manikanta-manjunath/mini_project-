#!/usr/bin/env node
const http = require('http');
const fs = require('fs');
const path = require('path');
const { exec } = require('child_process');

// Determine web root directory
let webRoot = __dirname;
if (fs.existsSync(path.join(__dirname, 'santalarch.com', 'index.html'))) {
  webRoot = path.join(__dirname, 'santalarch.com');
}

const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.wasm': 'application/wasm',
  '.glb': 'model/gltf-binary',
  '.gltf': 'model/gltf+json',
  '.bin': 'application/octet-stream',
  '.hdr': 'application/octet-stream',
  '.exr': 'application/octet-stream',
  '.woff2': 'font/woff2',
  '.woff': 'font/woff',
  '.ttf': 'font/ttf',
  '.webp': 'image/webp',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.ico': 'image/x-icon',
  '.csv': 'text/csv; charset=utf-8',
  '.pdf': 'application/pdf',
  '.txt': 'text/plain; charset=utf-8'
};

function parseRange(rangeHeader, totalSize) {
  if (!rangeHeader) return null;
  const match = rangeHeader.match(/bytes=(\d*)-(\d*)/);
  if (!match) return null;
  const start = match[1] ? parseInt(match[1], 10) : 0;
  const end = match[2] ? parseInt(match[2], 10) : totalSize - 1;
  if (isNaN(start) || isNaN(end) || start > end || end >= totalSize) return null;
  return { start, end };
}

function createServer() {
  return http.createServer((req, res) => {
    // Enable CORS
    res.setHeader('Access-Control-Allow-Origin', '*');
    res.setHeader('Access-Control-Allow-Methods', 'GET, HEAD, OPTIONS');
    res.setHeader('Access-Control-Allow-Headers', '*');

    if (req.method === 'OPTIONS') {
      res.writeHead(204);
      res.end();
      return;
    }

    if (req.method !== 'GET' && req.method !== 'HEAD') {
      res.writeHead(405, { 'Content-Type': 'text/plain' });
      res.end('Method Not Allowed');
      return;
    }

    let reqPath;
    try {
      const parsedUrl = new URL(req.url, 'http://localhost');
      reqPath = decodeURIComponent(parsedUrl.pathname);
    } catch {
      res.writeHead(400, { 'Content-Type': 'text/plain' });
      res.end('Bad Request');
      return;
    }

    // Normalize santalarch.com path prefix if present
    if (reqPath.startsWith('/santalarch.com')) {
      reqPath = reqPath.replace(/^\/santalarch\.com/, '') || '/';
    }

    if (reqPath === '/') {
      reqPath = '/index.html';
    }

    // Security check against directory traversal
    const resolvedPath = path.resolve(webRoot, '.' + reqPath);
    const safePath = path.relative(webRoot, resolvedPath);
    if (safePath === '..' || safePath.startsWith('..' + path.sep) || path.isAbsolute(safePath)) {
      res.writeHead(403, { 'Content-Type': 'text/plain' });
      res.end('Forbidden');
      return;
    }
    let filePath = resolvedPath;

    // If requested directory, look for index.html
    if (fs.existsSync(filePath) && fs.statSync(filePath).isDirectory()) {
      filePath = path.join(filePath, 'index.html');
    }

    // Check if file exists, or fallback to index.html for SPA routes
    if (!fs.existsSync(filePath) || !fs.statSync(filePath).isFile()) {
      // If it looks like a static asset, return 404
      if (path.extname(safePath)) {
        res.writeHead(404, { 'Content-Type': 'text/plain' });
        res.end(`404 Not Found: ${safePath}`);
        return;
      }
      // Otherwise route to index.html for client-side routing
      filePath = path.join(webRoot, 'index.html');
    }

    const stat = fs.statSync(filePath);
    const totalSize = stat.size;
    const ext = path.extname(filePath).toLowerCase();
    const contentType = MIME_TYPES[ext] || 'application/octet-stream';
    const isDynamic = ext === '.html' || ext === '.json' || ext === '.js' || ext === '.css';
    const cacheControl = isDynamic ? 'no-cache, no-store, must-revalidate' : 'public, max-age=3600';

    const range = parseRange(req.headers.range, totalSize);

    if (range) {
      const { start, end } = range;
      const chunkSize = end - start + 1;
      res.writeHead(206, {
        'Content-Range': `bytes ${start}-${end}/${totalSize}`,
        'Accept-Ranges': 'bytes',
        'Content-Length': chunkSize,
        'Content-Type': contentType,
        'Cache-Control': cacheControl
      });
      if (req.method === 'HEAD') {
        res.end();
      } else {
        fs.createReadStream(filePath, { start, end }).pipe(res);
      }
    } else {
      res.writeHead(200, {
        'Content-Length': totalSize,
        'Content-Type': contentType,
        'Accept-Ranges': 'bytes',
        'Cache-Control': cacheControl
      });
      if (req.method === 'HEAD') {
        res.end();
      } else {
        fs.createReadStream(filePath).pipe(res);
      }
    }
  });
}

function start(port = 3000) {
  const server = createServer();
  server.on('error', (err) => {
    if (err.code === 'EADDRINUSE') {
      console.log(`Port ${port} in use, trying ${port + 1}...`);
      start(port + 1);
    } else {
      console.error('Server error:', err);
    }
  });

  server.listen(port, () => {
    const url = `http://localhost:${port}`;
    console.log('\n==================================================');
    console.log(`   LITHIO Website Server Running!`);
    console.log(`   URL:      ${url}`);
    console.log(`   WebRoot:  ${webRoot}`);
    console.log('==================================================\n');
    console.log('Press Ctrl+C to stop the server.\n');

    // Auto open browser if flag or interactive
    if (process.env.NO_OPEN !== '1' && process.argv.includes('--open')) {
      const openCmd = process.platform === 'darwin' ? 'open'
                    : process.platform === 'win32' ? 'start'
                    : 'xdg-open';
      exec(`${openCmd} ${url}`);
    }
  });
}

const portArgIndex = process.argv.indexOf('--port');
const initialPort = portArgIndex !== -1 && process.argv[portArgIndex + 1]
  ? parseInt(process.argv[portArgIndex + 1], 10)
  : 3000;

start(initialPort);
