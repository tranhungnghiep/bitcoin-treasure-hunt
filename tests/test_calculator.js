// No DOM or network needed. Compare the actual inline calculator with the Python tables.
"use strict";
const fs = require("fs"), vm=require("vm"), path=require("path"), assert=require("assert");
function read(p) { return fs.readFileSync(path.join(__dirname, "..", p), "utf8"); }
const src=read("index.html").match(/<script id="model">([\s\S]*?)<\/script>/)[1];
const B=vm.runInNewContext(src+"\nBTH",{Math:Math});
function rows(file) {
  // These tables contain unquoted identifiers and numbers.
  const lines=read("results/v05/"+file+".csv").trim().split(/\r?\n/);
  const columns=lines.shift().split(",");
  return lines.map(line=>{
    const cells=line.split(","), row={};
    assert.strictEqual(cells.length,columns.length);
    columns.forEach((k,i)=>{row[k]=cells[i]});
    return row;
  });
}
const sat=value=>Math.round(+value*1e8);
const pair=rows("claims").filter(r=>r.rule==="basic")[0];
// Migration is a separate state, even though the first block has equal amounts.
for (const T of [1,990,99999]) for (const floor of [0,4,8]) {
  const migration=B.claim(120000,null,T,floor,1000);
  assert.strictEqual(migration.net,119000);
  assert.strictEqual(migration.deposit,0);
  assert.deepStrictEqual(migration,B.claim(120000,0,T,floor,1000));
  assert.strictEqual(B.claim(1,null,T,floor,2).net,null);
  assert.strictEqual(B.claim(120000,T,T,floor,1000).deposit,60000);
  assert.strictEqual(B.claim(120000,3*T,T,floor,1000).deposit,90000);
  assert.strictEqual(B.claim(120000,10*T,T,floor,1000).gross,
    floor ? 120000/floor : 10909);
}
const a=B.claim(120000,330,990,0,1000);
assert.strictEqual(a.net,+pair.first_net);
assert.strictEqual(a.deposit,+pair.first_deposit);
assert.strictEqual(B.claim(120000,990,990,0,1000).net,+pair.second_net);
assert.strictEqual(B.claim(1,1,1,0,1).net,null);
assert.strictEqual(B.claim(1,0,1,0,1).net,0);
assert.strictEqual(B.claim(1e8,999990,99999,4,0).net,25000000);
const l=n=>B.ledger(990,0,1e8,2016,n,"pair");
assert.strictEqual(l(331).r.P,0);
assert.strictEqual(l(332).r.P,+pair.next_block_release);
assert.strictEqual(l(991).r.P,+pair.paid_through_second);
assert.strictEqual(l(991).r.D,+pair.total_deposits);
let inputs={}, cases=0;
for(const row of rows("blocks")) {
  if(+row.c!==0) continue;
  inputs[row.case]=row;
  const end=B.ledger(+row.T,+row.floor_den,1e8,+row.K,+row.n_end,"full");
  assert.strictEqual(end.maxE,sat(row.saturated_max_gap_btc));
  assert.strictEqual(end.maxZ,sat(row.combined_max_adv_btc));
  assert.strictEqual(B.limit(+row.T,1e8),sat(row.sharp_max_gap_btc));
}
for (const r of rows("checkpoints")) {
  const cfg=inputs[r.case];
  if(!cfg) continue;
  const m=B.ledger(+cfg.T,+cfg.floor_den,1e8,+cfg.K,+r.n,"full");
  assert.strictEqual(m.r.D,sat(r.deposits_btc));
  assert.strictEqual(m.r.P,sat(r.reserve_paid_btc));
  assert.strictEqual(m.r.B,sat(r.balance_btc));
  assert.strictEqual(m.q.D-m.r.D,sat(r.gross_adv_btc));
  assert.strictEqual(m.q.P-m.r.P,sat(r.release_gap_btc));
  assert.strictEqual(m.q.B-m.r.B,sat(r.combined_adv_btc));
  cases++;
}
assert(cases>=60);
for (const row of rows("policy")) {
  assert.strictEqual(B.limit(+row.max_T,1e8),sat(row.peak_btc));
  assert.strictEqual(B.limit(+row.max_T+1,1e8),sat(row.next_peak_btc));
}
for (const name of ["full","early","late","sparse","pair"]) {
  for (const T of [1,10,101]) for (const f of [0,4,8]) {
    const result=B.ledger(T,f,1e6,1,10*T,name);
    assert(result.maxE<=B.limit(T,1e6));
    for (const s of [result.r,result.q]) assert.strictEqual(s.D,s.B+s.P);
  }
}
console.log("Calculator passed: "+cases+" block checkpoints, two claims, four policy limits and five paths.");
