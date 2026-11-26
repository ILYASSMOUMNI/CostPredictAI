import {defineConfig} from '@playwright/test';
export default defineConfig({
 testDir:'./tests',testMatch:'**/*.spec.ts',workers:1,timeout:60000,
 use:{baseURL:process.env.WEB_ORIGIN||'http://127.0.0.1:3000',headless:true,
 launchOptions:{executablePath:process.env.CHROME_PATH||undefined}},
});
