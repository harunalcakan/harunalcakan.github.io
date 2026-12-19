(() => {
  const root = document.documentElement;
  const code = root.dataset.analyticsCode;
  // Local preview, editor, forks and alternative hosts never generate visits.
  if (!code || location.origin !== root.dataset.analyticsOrigin || location.protocol !== "https:") return;
  const endpoint = "https://" + code + ".goatcounter.com";
  const script = document.createElement("script");
  // One logical path for every public page and both languages. GoatCounter
  // deduplicates repeats of this path within its session window.
  script.dataset.goatcounter = endpoint + "/count";
  script.dataset.goatcounterSettings = JSON.stringify({path:"/portfolio",title:"Portfolio"});
  script.async = true;
  script.src = "https://gc.zgo.at/count.js";
  document.head.appendChild(script);
  const counter = document.getElementById("visit-counter");
  if (counter) {
    fetch(endpoint + "/counter/" + encodeURIComponent("/portfolio") + ".json")
      .then(r => { if(!r.ok) throw new Error("Unavailable"); return r.json(); })
      .then(data => {
        if (typeof data.count === "string" && /^[\d,.\s]+$/.test(data.count)) {
          document.getElementById("visit-count").textContent = data.count;
          counter.hidden = false;
        }
      }).catch(() => {}); // private/disabled counter or network failure: hide, never fake counts.
  }
})();
