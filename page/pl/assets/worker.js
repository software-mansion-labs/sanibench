"use strict";
self.window = self;
const asked = new URLSearchParams(self.location.search).get("data");
importScripts("../" + (asked || "data/sanibench.js"), "aggregate.js", "profile.js", "tables.js");
const model = self.SaniAggregate.prepare(self.SANIBENCH);
let current = null;

function pump(job) {
  if (job.cancelled) {
    current = null;
    self.postMessage({ key: job.key, cancelled: true });
    return;
  }
  const step = self.SaniTables.drive(job.run, job.slice);
  if (!step.done) {
    setTimeout(() => pump(job));
    return;
  }
  current = null;
  self.postMessage({ key: job.key, numbers: step.value });
}

self.onmessage = ({ data: job }) => {
  if (job.load) {
    importScripts("../" + job.load.file);
    const evidence = self.SANIBENCH_TIERS[job.load.file];
    Object.assign(self.SANIBENCH.evidence, evidence);
    self.SaniAggregate.addEvidence(model, evidence);
    return;
  }
  if (job.cancel) {
    if (current && current.key === job.cancel) current.cancelled = true;
    return;
  }
  current = { key: job.key, slice: job.slice, cancelled: false, run: self.SaniTables.steps(model, self.SANIBENCH, job.profile, job.lang, job.tier, job.table) };
  pump(current);
};
