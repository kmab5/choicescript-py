import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import path from "path";

export default defineConfig({
    plugins: [react()],
    server: {
        port: 3000,
        open: true,
        proxy: {
            // Proxy /img requests to the mygame/img folder via the Python server
            "/img": {
                target: "http://localhost:8080",
                changeOrigin: true,
            },
            // Proxy /audio requests to the mygame/audio folder via the Python server
            "/audio": {
                target: "http://localhost:8080",
                changeOrigin: true,
            },
        },
    },
    resolve: {
        alias: {
            // Allow importing from mygame folders in dev
            "/img": path.resolve(__dirname, "../mygame/img"),
            "/audio": path.resolve(__dirname, "../mygame/audio"),
        },
    },
});
