(function () {
  "use strict";
  const KEEP = 48;
  const RANK = { view: 0, far: 1, draft: 2, ahead: 3 };
  const SLICE = 12;

  function make({ data, source, model, aggregate: A, tables: T, profile: P, state, show }) {
    const files = Object.fromEntries(data.tiers.map((tier) => [tier.id, tier.files]));
    const kept = new Map(), queue = [], loading = new Map();
    let worker = null, asked = null;

    function keyOf(table, view) {
      const { profile } = view;
      return [table, profile.policies, profile.organizations, profile.public_bodies, profile.documents, profile.base, view.lang, view.tier].join(" ");
    }

    function keep(key, numbers) {
      kept.delete(key);
      kept.set(key, numbers);
      if (kept.size > KEEP) kept.delete(kept.keys().next().value);
    }

    function get(table, view) { return kept.get(keyOf(table, view)); }

    function compute(table, view) {
      keep(keyOf(table, view), T.numbers(model, data, view.profile, view.lang, view.tier, table));
    }

    const needed = (why) => why === "view" || why === "far";
    const stale = (job) => needed(job.why) && keyOf(job.table, state[job.table]) !== job.key;
    const urgent = () => queue.length && RANK[queue[0].why] < RANK[asked.why];

    function enqueue(job) {
      const at = queue.findIndex((one) => RANK[one.why] > RANK[job.why]);
      queue.splice(at < 0 ? queue.length : at, 0, job);
    }

    function ask(table, view, why) {
      const key = keyOf(table, view);
      if (kept.has(key) || (!worker && RANK[why] > RANK.far) || !loaded(view)) return;
      if (asked && asked.key === key) {
        if (RANK[why] < RANK[asked.why]) asked.why = why;
        return;
      }
      if (queue.some((job) => job.key === key && RANK[job.why] <= RANK[why])) return;
      for (let i = queue.length - 1; i >= 0; i -= 1) {
        const job = queue[i];
        if (job.key === key || (why !== "ahead" && job.table === table && (job.why === why || (needed(job.why) && needed(why))))) {
          queue.splice(i, 1);
        }
      }
      enqueue({ key, table, view: { ...view, profile: P.copyOf(view.profile) }, why });
      if (asked && (stale(asked) || urgent()) && worker) worker.postMessage({ cancel: asked.key });
      next();
    }

    function next() {
      while (queue.length && stale(queue[0])) queue.shift();
      if (asked || !queue.length) return;
      const job = asked = queue.shift(), { profile, lang, tier } = job.view;
      if (worker) worker.postMessage({ key: job.key, table: job.table, profile, lang, tier, slice: SLICE });
      else requestAnimationFrame(() => setTimeout(() => slice(job, job.run || T.steps(model, data, profile, lang, tier, job.table))));
    }

    function slice(job, run) {
      if (stale(job) || urgent()) {
        asked = null;
        if (!stale(job)) enqueue({ ...job, run });
        next();
        return;
      }
      const step = T.drive(run, SLICE);
      if (step.done) arrived(job.key, step.value);
      else setTimeout(() => slice(job, run));
    }

    function arrived(key, numbers) {
      keep(key, numbers);
      asked = null;
      for (const table of Object.keys(state)) if (key === keyOf(table, state[table])) show(table, numbers);
      next();
    }

    function drop(table) {
      for (let i = queue.length - 1; i >= 0; i -= 1) if (queue[i].why === "ahead" && queue[i].table === table) queue.splice(i, 1);
    }

    function ahead(table) {
      const view = state[table];
      drop(table);
      if (!view.profile.documents) for (const lang of ["", "pl", "en"]) ask(table, { ...view, lang }, "ahead");
      for (const tier of data.tiers) ask(table, { ...view, tier: tier.id }, "ahead");
      for (const preset of data.presets) ask(table, { ...view, ...P.chosen(preset) }, "ahead");
    }

    function fileOf(view) { return files[view.tier][view.profile.base || data.presets[0].name]; }

    function loaded(view) {
      const file = fileOf(view);
      return !file || (loading.has(file) && loading.get(file).done);
    }

    function load(view) {
      const file = fileOf(view);
      if (!loading.has(file)) {
        const entry = { done: false };
        entry.promise = new Promise((resolve, reject) => {
          const script = document.createElement("script");
          script.src = file;
          const fail = () => { script.remove(); loading.delete(file); reject(new Error(file)); };
          script.onload = () => {
            const evidence = (window.SANIBENCH_TIERS || {})[file];
            if (!evidence) { fail(); return; }
            Object.assign(data.evidence, evidence);
            A.addEvidence(model, evidence);
            if (worker) worker.postMessage({ load: { file } });
            entry.done = true;
            resolve();
          };
          script.onerror = fail;
          document.head.append(script);
        });
        loading.set(file, entry);
      }
      return loading.get(file).promise;
    }

    function start() {
      try {
        worker = new Worker("assets/worker.js" + (source ? "?data=" + encodeURIComponent(source) : ""));
      } catch {
        return;
      }
      worker.onmessage = ({ data: found }) => {
        if (!found.cancelled) { arrived(found.key, found.numbers); return; }
        const job = asked;
        asked = null;
        if (job && !stale(job)) enqueue(job);
        next();
      };
      worker.onerror = (event) => {
        event.preventDefault();
        worker.terminate();
        worker = null;
        queue.length = 0;
        asked = null;
        for (const table of Object.keys(state)) ask(table, state[table], "view");
      };
    }

    return { get, compute, ask, ahead, drop, loaded, load, start };
  }

  window.SaniNumbers = { make };
})();
