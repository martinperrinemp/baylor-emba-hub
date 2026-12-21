import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {publicDataResponse,PUBLIC_DATA_FILES} from "../src/public.mjs";

test("Only explicitly public JSON filenames can be retrieved",async()=>{
 let fetched=false;
 const r=await publicDataResponse("../private/secrets.json",async()=>{fetched=true;return new Response("{}");});
 assert.equal(r.status,404);
 assert.equal(fetched,false);
 assert.deepEqual(PUBLIC_DATA_FILES.includes("assignments.json"),true);
 assert.equal(PUBLIC_DATA_FILES.includes("prep.json"),true);
 assert.equal(PUBLIC_DATA_FILES.includes("terms.json"),true);
});

test("Serves allowed GitHub JSON with short-lived public caching",async()=>{
 let requested="";
 const r=await publicDataResponse("assignments.json",async url=>{
  requested=url;
  return new Response('{"schema_version":"1.0.0","records":[]}',{status:200,headers:{"content-length":"41"}});
 });
 assert.equal(r.status,200);
 assert.deepEqual((await r.json()).records,[]);
 assert.equal(r.headers.get("access-control-allow-origin"),"*");
 assert.match(r.headers.get("cache-control"),/max-age=60/);
 assert.equal(requested,"https://raw.githubusercontent.com/martinperrinemp/baylor-emba-hub/main/data/assignments.json");
});

test("Failures fail closed instead of inventing public dates",async()=>{
 const r=await publicDataResponse("assignments.json",async()=>new Response("blocked",{status:403}));
 assert.equal(r.status,502);
 assert.match((await r.json()).error,/could not be checked/);
});
test("Invalid and oversize JSON cannot populate the public endpoint",async()=>{
 const invalid=await publicDataResponse("manifest.json",async()=>new Response("<html>invalid</html>"));
 assert.equal(invalid.status,502);
 const oversized=await publicDataResponse("assignments.json",async()=>new Response("{}",{headers:{"content-length":"300000"}}));
 assert.equal(oversized.status,502);
});

test("Read-only prep file is explicitly allowed and fetches only public GitHub data",async()=>{
 let requestUrl="";
 const response=await publicDataResponse("prep.json",async url=>{
  requestUrl=url;
  return new Response(JSON.stringify({schema_version:"1.0.0",records:[{id:"example"}]}),{status:200});
 });
 assert.equal(response.status,200);
 assert.equal((await response.json()).records[0].id,"example");
 assert.equal(requestUrl,"https://raw.githubusercontent.com/martinperrinemp/baylor-emba-hub/main/data/prep.json");
});

const registry=JSON.parse(readFileSync(new URL("../../data/terms.json",import.meta.url),"utf8"));

test("Serves the public trimester registry from main without inferring the active term",async()=>{
 let requested;
 const r=await publicDataResponse("terms.json",async url=>{
  requested=url;
  return Response.json(registry);
 });
 assert.equal(requested,"https://raw.githubusercontent.com/martinperrinemp/baylor-emba-hub/main/data/terms.json");
 assert.equal(r.status,200);
 assert.deepEqual(await r.json(),registry);
});

test("Missing, malformed or inconsistent term snapshots fail without caching",async()=>{
 const [first,...rest]=registry.terms;
 const invalid=[
  new Response("missing",{status:404}),new Response("{"),Response.json({}),
  Response.json({...registry,terms:[]}),
  Response.json({...registry,terms:[first,first,...rest]}),
  Response.json({...registry,terms:[{...first,status:"unknown"},...rest]}),
  Response.json({...registry,terms:[{...first,start_date:"2026-02-30"},...rest]}),
  Response.json({...registry,active_term_id:"2099-fall"}),
  Response.json({...registry,terms:[{...first,student_name:"Fictional"},...rest]})
 ];
 for(const snapshot of invalid){
  const r=await publicDataResponse("terms.json",async()=>snapshot);
  assert.equal(r.status,502);
  assert.equal(r.headers.get("cache-control"),"no-store");
  assert.equal((await r.json()).ok,false);
 }
});

test("The snapshot limit counts streamed UTF-8 bytes even without a reliable content length",async()=>{
 const body=JSON.stringify({...registry,notes:"é".repeat(100)});
 const atLimit=body+" ".repeat(256000-Buffer.byteLength(body));
 const valid=await publicDataResponse("terms.json",async()=>new Response(atLimit));
 assert.equal(valid.status,200);
 for(const headers of [{},{"content-length":"100"}]){
  const oversized=await publicDataResponse("terms.json",async()=>new Response(atLimit+" ",{headers}));
  assert.equal(oversized.status,502);
  assert.equal(oversized.headers.get("cache-control"),"no-store");
 }
});
