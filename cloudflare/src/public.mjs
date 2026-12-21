/** Public, read-only, strictly allowlisted snapshots of approved GitHub data.
 * No D1 access, no Canvas, no secrets and no writes. */
export const PUBLIC_DATA_FILES = Object.freeze([
  "manifest.json",
  "assignments.json",
  "terms.json",
  "prep.json",
  "program-calendar.json",
  "resources.json",
  "ai-policies.json",
  "changes.json",
  "open-alerts.json",
  "lessons-learned.json"
]);
const REPO = "martinperrinemp/baylor-emba-hub";
const MAX_BYTES = 256000;

async function readSnapshot(remote) {
  if (Number(remote.headers.get("content-length")) > MAX_BYTES) throw new Error("Public data file too large");
  // Content-Length can be absent or describe compressed data.
  const decoder = new TextDecoder("utf-8", {fatal:true});
  let bytes = 0, body = "";
  for await (const chunk of remote.body) {
    bytes += chunk.byteLength;
    if (bytes > MAX_BYTES) throw new Error("Public data file too large");
    body += decoder.decode(chunk, {stream:true});
  }
  return JSON.parse(body + decoder.decode());
}

// Check the public registry shape without pinning the active term in the Worker.
function validRegistry(data) {
  const fields = ["schema_version","program","period_type","active_term_id","notes","terms"];
  const termFields = ["id","label","status","start_date","end_date","graduation_term"];
  const text = value => typeof value === "string" && value.trim().length > 0;
  const date = value => value === null || (text(value) && /^\d{4}-\d{2}-\d{2}$/.test(value)
    && new Date(value).toISOString().slice(0,10) === value);
  if (!Object.keys(data).every(key => fields.includes(key)) || !text(data.schema_version)
      || !text(data.program) || data.period_type !== "trimester" || !Array.isArray(data.terms)
      || ("notes" in data && typeof data.notes !== "string")) return false;
  const ids = new Set();
  for (const term of data.terms) {
    if (!term || !Object.keys(term).every(key => termFields.includes(key))
        || !text(term.id) || !/^20\d{2}-(fall|spring|summer)$/.test(term.id) || ids.has(term.id)
        || !text(term.label) || term.label.length < 3 || typeof term.graduation_term !== "boolean"
        || !date(term.start_date) || !date(term.end_date)
        || (term.start_date && term.end_date && term.start_date > term.end_date)
        || !["active","previous","planned"].includes(term.status)
        || (term.status === "active") !== (term.id === data.active_term_id)) return false;
    ids.add(term.id);
  }
  return ids.has(data.active_term_id);
}

export async function publicDataResponse(filename, fetcher = fetch) {
  if (!PUBLIC_DATA_FILES.includes(filename)) {
    return Response.json({ok:false,error:"Unknown public data file"},{status:404,headers:{"Cache-Control":"no-store"}});
  }
  try {
    // Repository content is public and explicitly reviewed before publication.
    // The fixed allowlist prevents arbitrary URL fetches (SSRF).
    const uri="https://raw.githubusercontent.com/"+REPO+"/main/data/"+filename;
    const remote=await fetcher(uri,{
      headers:{"Accept":"application/json","User-Agent":"baylor-emba-cohort-hub/1.0"},
      cf:{cacheEverything:true,cacheTtl:60}
    });
    if (!remote.ok) throw new Error("Public GitHub snapshot unavailable");
    const parsed=await readSnapshot(remote);
    if(!parsed||typeof parsed!=="object"||Array.isArray(parsed))throw new Error("Unexpected public JSON shape");
    if(filename==="terms.json" && !validRegistry(parsed))throw new Error("Invalid trimester registry");
    return Response.json(parsed,{headers:{
      "Cache-Control":"public, max-age=60, s-maxage=60",
      "Access-Control-Allow-Origin":"*",
      "X-Content-Type-Options":"nosniff"
    }});
  } catch {
    return Response.json({ok:false,error:"Public GitHub data could not be checked right now. Verify deadlines in official course instructions."},{
      status:502,
      headers:{"Cache-Control":"no-store","Access-Control-Allow-Origin":"*"}
    });
  }
}
