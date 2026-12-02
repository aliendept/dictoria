/* Dictoria website: theme toggle, language choice, small enhancements.
   No cookies, no tracking, no network requests. localStorage only keeps
   the visitor's own theme and language choice in this browser. */
(function () {
    "use strict";

    var root = document.documentElement;
    var KEY_THEME = "dictoria.theme";
    var KEY_LANG = "dictoria.lang";
    var KEY_SEEN = "dictoria.seen";

    function store(key, value) {
        try { localStorage.setItem(key, value); return true; } catch (e) { return false; }
    }
    function load(key) {
        try { return localStorage.getItem(key); } catch (e) { return undefined; }
    }

    /* Language: one redirect on the very first visit -------------------------- */
    (function firstVisitLanguage() {
        // The same page in every language: the switcher's own (relative) links.
        var links = document.querySelectorAll(".lang-switch a[data-lang]");
        var available = {};
        var count = 0;
        for (var i = 0; i < links.length; i++) {
            available[links[i].getAttribute("data-lang").toLowerCase()] = links[i].href;
            count++;
        }
        if (count < 2) return;
        var seen = load(KEY_SEEN);
        var chosen = load(KEY_LANG);
        if (seen === undefined) return;            // storage unavailable: never redirect (no loops)
        store(KEY_SEEN, "1");
        if (seen || chosen) return;                // not the first visit, or an explicit choice
        if (root.lang !== "en") return;            // only from the English pages
        if (location.hash) return;                 // a deep link
        if (navigator.webdriver || /bot|crawl|spider|slurp|preview|lighthouse|headless/i.test(navigator.userAgent)) return;
        try { if (document.referrer && new URL(document.referrer).origin === location.origin) return; } catch (e) {}
        var prefs = navigator.languages || [navigator.language || ""];
        for (var j = 0; j < prefs.length; j++) {
            var full = (prefs[j] || "").toLowerCase();
            var base = full.split("-")[0];
            var match = available[full] ? full : (available[base] ? base : null);
            if (!match) continue;
            if (match !== "en") location.replace(available[match]);
            return;                                 // the first available preference wins
        }
    })();

    document.addEventListener("click", function (event) {
        var link = event.target.closest && event.target.closest("a[data-lang]");
        if (link) store(KEY_LANG, link.getAttribute("data-lang"));
    });

    /* Theme ------------------------------------------------------------------- */
    var media = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;
    var themeColor = document.querySelector('meta[name="theme-color"]');

    function currentTheme() {
        var set = root.getAttribute("data-theme");
        if (set === "light" || set === "dark") return set;
        return media && media.matches ? "dark" : "light";
    }

    function syncTheme() {
        var theme = currentTheme();
        if (themeColor) themeColor.setAttribute("content", theme === "dark" ? "#1E1F22" : "#F4EFE7");
        var buttons = document.querySelectorAll(".theme-toggle");
        for (var i = 0; i < buttons.length; i++) {
            var b = buttons[i];
            b.setAttribute("aria-label", theme === "dark" ? b.getAttribute("data-label-light") : b.getAttribute("data-label-dark"));
        }
    }

    function ready(fn) {
        if (document.readyState !== "loading") fn(); else document.addEventListener("DOMContentLoaded", fn);
    }

    ready(function () {
        syncTheme();
        var toggles = document.querySelectorAll(".theme-toggle");
        for (var i = 0; i < toggles.length; i++) {
            toggles[i].addEventListener("click", function () {
                var next = currentTheme() === "dark" ? "light" : "dark";
                root.setAttribute("data-theme", next);
                store(KEY_THEME, next);
                syncTheme();
            });
        }
        if (media) {
            var onChange = function () { syncTheme(); };
            if (media.addEventListener) media.addEventListener("change", onChange); else if (media.addListener) media.addListener(onChange);
        }

        /* Close the compact language menu on Escape or an outside tap. */
        var menus = document.querySelectorAll(".lang-menu");
        document.addEventListener("click", function (event) {
            for (var m = 0; m < menus.length; m++) if (!menus[m].contains(event.target)) menus[m].open = false;
        });
        document.addEventListener("keydown", function (event) {
            if (event.key !== "Escape") return;
            for (var m = 0; m < menus.length; m++) if (menus[m].open) { menus[m].open = false; menus[m].querySelector("summary").focus(); }
        });

        /* Reveal on scroll. */
        var items = document.querySelectorAll(".reveal");
        var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        if (!("IntersectionObserver" in window) || reduce) {
            for (var r = 0; r < items.length; r++) items[r].classList.add("in");
        } else {
            var observer = new IntersectionObserver(function (entries) {
                entries.forEach(function (entry) {
                    if (entry.isIntersecting) { entry.target.classList.add("in"); observer.unobserve(entry.target); }
                });
            }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
            for (var o = 0; o < items.length; o++) observer.observe(items[o]);
        }

        /* Gallery arrows. */
        var galleries = document.querySelectorAll("[data-gallery]");
        for (var g = 0; g < galleries.length; g++) (function (gallery) {
            var track = gallery.querySelector(".gallery-track");
            var prev = gallery.querySelector('[data-dir="-1"]');
            var next = gallery.querySelector('[data-dir="1"]');
            if (!track || !prev || !next) return;
            var rtl = getComputedStyle(track).direction === "rtl";
            function step() {
                var item = track.querySelector(".shot");
                return item ? item.getBoundingClientRect().width + 20 : track.clientWidth * 0.8;
            }
            function update() {
                var max = track.scrollWidth - track.clientWidth - 2;
                var pos = Math.abs(track.scrollLeft);
                prev.disabled = pos <= 2;
                next.disabled = pos >= max;
            }
            function go(dir) {
                track.scrollBy({ left: (rtl ? -dir : dir) * step(), behavior: reduce ? "auto" : "smooth" });
            }
            prev.addEventListener("click", function () { go(-1); });
            next.addEventListener("click", function () { go(1); });
            track.addEventListener("scroll", update, { passive: true });
            window.addEventListener("resize", update);
            update();
        })(galleries[g]);
    });
})();
