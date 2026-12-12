/* Highlight-only Fan-tab tour (lead #91). Vendored driver.js, no CDN.
   This file never clicks a button. */
(function () {
  var KEY = "fansim.tour_seen";

  function popover(title, description) {
    return { title: title, description: description, focus: "popover" };
  }

  function steps() {
    return [
      {
        popover: popover(
          "Welcome",
          "A short look around the Fan tab. Nothing here starts a run."
        ),
      },
      {
        element: "#tour-preset",
        popover: popover(
          "Application",
          "Pick the airflow resistance. Assess uses this hose."
        ),
      },
      {
        element: "#tour-fan-curve",
        popover: popover(
          "Results",
          "The scatter is the fan curve of scored designs."
        ),
      },
      {
        element: "#tour-assess",
        popover: popover(
          "Assess",
          "Scores the current sliders. The tour does not press it."
        ),
      },
      {
        element: "#tour-optimize",
        popover: popover(
          "Optimize",
          "A long search. Expert only. The tour does not press it."
        ),
      },
      {
        element: "#tour-export",
        popover: popover(
          "Export",
          "Writes a print file. The tour does not press it."
        ),
      },
    ];
  }

  function visible(step) {
    if (!step.element) return true;
    var node = document.querySelector(step.element);
    if (!node) return false;
    var style = window.getComputedStyle(node);
    return style.display !== "none" && style.visibility !== "hidden";
  }

  function remember() {
    try {
      window.localStorage.setItem(KEY, "1");
    } catch (err) {
      /* storage blocked: do not auto-start next time either */
    }
  }

  function start() {
    if (!window.driver || !window.driver.js || !window.driver.js.driver) return;
    var chosen = steps().filter(visible);
    if (!chosen.length) return;
    remember();
    var tour = window.driver.js.driver({
      disableActiveInteraction: true,
      advanceOnClick: false,
      steps: chosen,
    });
    tour.drive();
  }

  function maybe() {
    var seen = null;
    try {
      seen = window.localStorage.getItem(KEY);
    } catch (err) {
      return;
    }
    if (seen) return;
    start();
  }

  document.addEventListener("keydown", function (ev) {
    if (!document.body.classList.contains("driver-active")) return;
    var pop = document.querySelector(".driver-popover");
    if (pop && pop.contains(ev.target)) return;
    if (ev.key === "Enter" || ev.key === " ") {
      ev.preventDefault();
      ev.stopPropagation();
    }
  }, true);

  window.fansimTour = { start: start, maybe: maybe };
})();
