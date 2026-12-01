/*
 * @Author: Meiyizhi
 * @Date: 2025-06-05 22:52:25
 * @LastEditTime: 2026-11-27 14:11:56
 * @Description: 
 */
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { fileURLToPath } from 'url';
import AutoImport from 'unplugin-auto-import/vite';
import Components from 'unplugin-vue-components/vite';
import { ElementPlusResolver } from 'unplugin-vue-components/resolvers';
import { resolve } from 'path'

const __dirname = fileURLToPath(new URL('.', import.meta.url));

// https://vite.dev/config/
export default defineConfig({
  plugins: [
		vue(),
		AutoImport({
			resolvers: [ElementPlusResolver()],
			imports: ['vue', 'vue-router'],
			dts: 'src/auto-imports.d.ts',
		}),
		Components({
			resolvers: [
				ElementPlusResolver({
					importStyle: 'sass',
				})
			],
			dts: 'src/components.d.ts',
		})
	],
	resolve: {
		alias: {
			"@": resolve(__dirname, "./src"),
			"@components": resolve(__dirname, "./src/components"),
		},
	},
	server: {
		// host: '0.0.0.0',
		port: 8080,
		https: false,
		strictPort: true ,
		proxy: {
			'/api': {
				target: 'http://localhost:7788/',
				changeOrigin: true,
				rewrite: path => path.replace(/^\/api/, '')
			}
		}
	}
})
