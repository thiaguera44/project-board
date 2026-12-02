import { readFileSync } from 'node:fs';
import { defineConfig } from 'vitest/config';
const { version } = JSON.parse(readFileSync(new URL('./package.json', import.meta.url), 'utf8'));
export default defineConfig({
 define:{__APP_VERSION__:JSON.stringify(version)},
 esbuild:{jsx:'automatic'},
 server:{fs:{allow:['..']}},
 test:{maxWorkers:2,testTimeout:10000,environment:'jsdom',include:['tests/ui/**/*.test.tsx'],setupFiles:['tests/ui/setup.ts'],restoreMocks:true,clearMocks:true},
});
