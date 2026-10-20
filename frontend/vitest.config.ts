import { defineConfig } from 'vitest/config';
export default defineConfig({
 esbuild:{jsx:'automatic'},
 test:{maxWorkers:2,testTimeout:10000,environment:'jsdom',include:['tests/ui/**/*.test.tsx'],setupFiles:['tests/ui/setup.ts'],restoreMocks:true,clearMocks:true},
});
