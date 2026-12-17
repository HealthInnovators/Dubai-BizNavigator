import assert from "node:assert/strict";
import fs from "node:fs";
import { stripTypeScriptTypes } from "node:module";
import test from "node:test";
const source=fs.readFileSync(new URL("../services/authClient.ts",import.meta.url),"utf8");
const boundary=source.slice(source.indexOf("let refreshAttempt:"),source.indexOf("export async function authenticatedFetch"));
const compiled=stripTypeScriptTypes(boundary,{mode:"strip"}).replace("export async function", "async function");
function harness(fetch) {
 let stored={refreshToken:"SYNTHETIC_REFRESH_OLD"};let saves=0;let clears=0;
 const refresh=new Function("getStoredTokens","saveStoredTokens","clearStoredTokens","fetch","frontendEnv","TokenResponseSchema",compiled+";return refreshAccessToken;")(()=>stored,(next)=>{stored={refreshToken:next.refresh_token};saves++;},()=>{stored=null;clears++;},fetch,{apiBaseUrl:"https://api.example.invalid"},{parse:(x)=>x});
 return {refresh,set:(value)=>{stored=value;},state:()=>({stored,saves,clears})};
}
test("concurrent 401 recovery shares one refresh rotation",async()=>{
 let resolve;let calls=0;const pending=new Promise(r=>{resolve=r;});
 const h=harness(async()=>{calls++;return pending;});
 const a=h.refresh();const b=h.refresh();
 resolve({ok:true,json:async()=>({refresh_token:"SYNTHETIC_NEW"})});
 await Promise.all([a,b]);assert.equal(calls,1);assert.equal(h.state().saves,1);
});
test("logout during refresh cannot restore old credentials",async()=>{
 let resolve;const pending=new Promise(r=>{resolve=r;});const h=harness(async()=>pending);
 const run=h.refresh();h.set(null);resolve({ok:true,json:async()=>({refresh_token:"SYNTHETIC_NEW"})});
 assert.equal(await run,null);assert.equal(h.state().stored,null);assert.equal(h.state().saves,0);
});
test("failed stale refresh cannot clear a switched identity",async()=>{
 let resolve;const pending=new Promise(r=>{resolve=r;});const h=harness(async()=>pending);
 const run=h.refresh();h.set({refreshToken:"SYNTHETIC_OTHER_IDENTITY"});resolve({ok:false});
 assert.equal(await run,null);assert.equal(h.state().clears,0);assert.equal(h.state().stored.refreshToken,"SYNTHETIC_OTHER_IDENTITY");
});
