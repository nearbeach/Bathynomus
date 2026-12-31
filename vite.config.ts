import { fileURLToPath, URL } from 'node:url';
import vue from '@vitejs/plugin-vue';
import { defineConfig } from 'vitest/config';

const root = fileURLToPath(new URL('./', import.meta.url));

export default defineConfig(({ command }) => ({
    // The dev server uses the same path as Django. The build uses relative paths, so it works with any STATIC_URL
    base: command === 'serve' ? '/static/Bathynomus/' : './',
    build: {
        emptyOutDir: true,
        manifest: 'manifest.json',
        outDir: 'Bathynomus/static/Bathynomus',
        rolldownOptions: {
            input: {
                main: 'src/main.ts',
                login: 'src/login.ts',
            },
        },
    },
    plugins: [vue()],
    resolve: {
        alias: {
            '@': fileURLToPath(new URL('./src', import.meta.url)),
        },
    },
    server: {
        // The page is served by Django, so everything Vite links to needs the address of the dev server
        origin: 'http://localhost:5173',
        port: 5173,
        strictPort: true,
        watch: {
            // Full paths, as the project itself is usually in a folder called Bathynomus too
            ignored: ['venv', 'Bathynomus', 'docs'].map((folder) => `${root}${folder}/**`),
        },
    },
    test: {
        environment: 'jsdom',
        include: ['src/**/*.spec.ts'],
        restoreMocks: true,
    },
}));
