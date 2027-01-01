(function () {
  var TRACKS = [
    {
      title: "Alma Redemptoris Mater",
      src: "/assets/audio/gregoriano/Alma-Redemptoris-Mater.mp3",
      artist: "Rick Dechance",
      source: "https://commons.wikimedia.org/wiki/File:Alma_Redemptoris_Mater.ogg",
      license: "CC BY-SA 3.0",
      licenseUrl: "https://creativecommons.org/licenses/by-sa/3.0/",
    },
    {
      title: "Antiphona et Magnificat",
      src: "/assets/audio/gregoriano/Antiphona-et-Magnificat.mp3",
      artist: "Schola Gregoriana",
      source: "https://commons.wikimedia.org/wiki/File:Schola_Gregoriana-Antiphona_et_Magnificat.ogg",
      license: "CC BY-SA 3.0",
      licenseUrl: "https://creativecommons.org/licenses/by-sa/3.0/",
    },
    {
      title: "Ave Maria",
      src: "/assets/audio/gregoriano/Ave-Maria.mp3",
      artist: "Schola Gregoriana",
      source: "https://commons.wikimedia.org/wiki/File:Schola_Gregoriana-Ave_Maria.ogg",
      license: "CC BY-SA 3.0",
      licenseUrl: "https://creativecommons.org/licenses/by-sa/3.0/",
    },
    {
      title: "Crux fidelis",
      src: "/assets/audio/gregoriano/Crux-fidelis.mp3",
      artist: "Adabo60ge",
      source: "https://commons.wikimedia.org/wiki/File:Crux_fidelis_(Graduale_2011).ogg",
      license: "CC BY-SA 3.0",
      licenseUrl: "https://creativecommons.org/licenses/by-sa/3.0/",
    },
    {
      title: "Cum angelis",
      src: "/assets/audio/gregoriano/Cum-angelis.mp3",
      artist: "Paterm",
      source: "https://commons.wikimedia.org/wiki/File:Gregorian_chant_-_Procedamus_in_pace_-_Cum_angelis_-_Psalm_24_(23)_(German-Polish_accent).ogg",
      license: "CC BY-SA 3.0",
      licenseUrl: "https://creativecommons.org/licenses/by-sa/3.0/",
    },
    {
      title: "De Profundis",
      src: "/assets/audio/gregoriano/De-profundis.mp3",
      artist: "Rick Dechance",
      source: "https://commons.wikimedia.org/wiki/File:De_profundis.ogg",
      license: "CC BY-SA 3.0",
      licenseUrl: "https://creativecommons.org/licenses/by-sa/3.0/",
    },
    {
      title: "Deus in adjutorium",
      src: "/assets/audio/gregoriano/Deus-in-adjutorium.mp3",
      artist: "Schola Gregoriana",
      source: "https://commons.wikimedia.org/wiki/File:Schola_Gregoriana-Deus_in_adjutorium_meum_intende.ogg",
      license: "CC BY-SA 3.0",
      licenseUrl: "https://creativecommons.org/licenses/by-sa/3.0/",
    },
    {
      title: "Dies Irae",
      src: "/assets/audio/gregoriano/Dies-Irae-2.mp3",
      artist: "Membeth",
      source: "https://commons.wikimedia.org/wiki/File:Dies.irae.ogg",
      license: "public domain",
      licenseUrl: "",
    },
    {
      title: "Ecce lignum Crucis",
      src: "/assets/audio/gregoriano/Ecce-lignum-Crucis.mp3",
      artist: "Membeth",
      source: "https://commons.wikimedia.org/wiki/File:Ecce.lignum.Crucis.ogg",
      license: "public domain",
      licenseUrl: "",
    },
    {
      title: "Gaudeamus omnes",
      src: "/assets/audio/gregoriano/Gaudeamus-omnes.mp3",
      artist: "Rick Dechance",
      source: "https://commons.wikimedia.org/wiki/File:Gaudeamus_omnes_-_Graduale_Aboense.ogg",
      license: "CC BY-SA 3.0",
      licenseUrl: "https://creativecommons.org/licenses/by-sa/3.0/",
    },
    {
      title: "Kyrie",
      src: "/assets/audio/gregoriano/Kyrie-2.mp3",
      artist: "Rick Dechance",
      source: "https://commons.wikimedia.org/wiki/File:Kyrie_55,_Vatican_ad_lib._VI,_Cambrai.ogg",
      license: "CC BY-SA 3.0",
      licenseUrl: "https://creativecommons.org/licenses/by-sa/3.0/",
    },
    {
      title: "Kyrie eleison, Vespers",
      src: "/assets/audio/gregoriano/Kyrie-eleison-Vespers.mp3",
      artist: "Schola Gregoriana",
      source: "https://commons.wikimedia.org/wiki/File:Schola_Gregoriana-Kyrie_eleison.ogg",
      license: "CC BY-SA 3.0",
      licenseUrl: "https://creativecommons.org/licenses/by-sa/3.0/",
    },
    {
      title: "Lamentation",
      src: "/assets/audio/gregoriano/Lamentation.mp3",
      artist: "Membeth",
      source: "https://commons.wikimedia.org/wiki/File:Lamentation.III.Karsamstag.ogg",
      license: "CC0",
      licenseUrl: "https://creativecommons.org/publicdomain/zero/1.0/",
    },
    {
      title: "Loquetur Dominus",
      src: "/assets/audio/gregoriano/Loquetur-Dominus.mp3",
      artist: "Rick Dechance",
      source: "https://commons.wikimedia.org/wiki/File:Loquetur_Dominus.ogg",
      license: "CC BY-SA 3.0",
      licenseUrl: "https://creativecommons.org/licenses/by-sa/3.0/",
    },
    {
      title: "Pater Noster",
      src: "/assets/audio/gregoriano/Pater-Noster.mp3",
      artist: "Schola Gregoriana",
      source: "https://commons.wikimedia.org/wiki/File:Schola_Gregoriana-Pater_Noster.ogg",
      license: "CC BY-SA 3.0",
      licenseUrl: "https://creativecommons.org/licenses/by-sa/3.0/",
    },
    {
      title: "Puer natus est",
      src: "/assets/audio/gregoriano/Puer-natus-est.mp3",
      artist: "Membeth",
      source: "https://commons.wikimedia.org/wiki/File:Puer.natus.est.ogg",
      license: "public domain",
      licenseUrl: "",
    },
    {
      title: "Resurrexi",
      src: "/assets/audio/gregoriano/Resurrexi.mp3",
      artist: "Hfst",
      source: "https://commons.wikimedia.org/wiki/File:Resurrexi-GR-1979.oga",
      license: "CC BY-SA 4.0",
      licenseUrl: "https://creativecommons.org/licenses/by-sa/4.0/",
    },
    {
      title: "Rorate caeli",
      src: "/assets/audio/gregoriano/Rorate-caeli.mp3",
      artist: "Membeth",
      source: "https://commons.wikimedia.org/wiki/File:Rorate.ogg",
      license: "public domain",
      licenseUrl: "",
    },
    {
      title: "Salve Regina",
      src: "/assets/audio/gregoriano/Salve-Regina.mp3",
      artist: "Les Petits Chanteurs de Passy",
      source: "https://commons.wikimedia.org/wiki/File:Petits_Chanteurs_de_Passy_-_Salve_Regina_de_Hermann_Contract.ogg",
      license: "CC BY-SA 3.0",
      licenseUrl: "https://creativecommons.org/licenses/by-sa/3.0/",
    },
    {
      title: "Tantum ergo",
      src: "/assets/audio/gregoriano/Tantum-ergo.mp3",
      artist: "Gareth Hughes",
      source: "https://commons.wikimedia.org/wiki/File:Tantum_Ergo_I_Gregorian.ogg",
      license: "CC BY-SA 3.0",
      licenseUrl: "https://creativecommons.org/licenses/by-sa/3.0/",
    },
    {
      title: "Ut queant laxis",
      src: "/assets/audio/gregoriano/Ut-queant-laxis.mp3",
      artist: "Membeth",
      source: "https://commons.wikimedia.org/wiki/File:Johannes.Hymnus.ogg",
      license: "public domain",
      licenseUrl: "",
    },
    {
      title: "Veni Creator Spiritus",
      src: "/assets/audio/gregoriano/Veni-Creator-Spiritus-2.mp3",
      artist: "Membeth",
      source: "https://commons.wikimedia.org/wiki/File:Veni.creator.spiritus.ogg",
      license: "public domain",
      licenseUrl: "",
    },
    {
      title: "Veni Sancte Spiritus",
      src: "/assets/audio/gregoriano/Veni-Sancte-Spiritus.mp3",
      artist: "Membeth",
      source: "https://commons.wikimedia.org/wiki/File:Veni.sancte.spiritus.ogg",
      license: "public domain",
      licenseUrl: "",
    },
    {
      title: "Victimae paschali laudes",
      src: "/assets/audio/gregoriano/Victimae-paschali-laudes.mp3",
      artist: "Membeth",
      source: "https://commons.wikimedia.org/wiki/File:Ostersequenz.ogg",
      license: "public domain",
      licenseUrl: "",
    },
  ];

  if (!TRACKS.length) {
    return;
  }

  var KEYS = {
    index: "gregorian.index",
    enabled: "gregorian.enabled",
    time: "gregorian.time",
    volume: "gregorian.volume",
    muted: "gregorian.muted",
    mode: "gregorian.mode",
  };

  function storage() {
    try {
      var test = "__gregorian_test__";
      window.sessionStorage.setItem(test, "1");
      window.sessionStorage.removeItem(test);
      return window.sessionStorage;
    } catch (error) {
      return null;
    }
  }

  var store = storage();
  if (!store) {
    return;
  }

  function toNumber(value, fallback) {
    var parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : fallback;
  }

  function toBoolean(value, fallback) {
    if (value === "true") return true;
    if (value === "false") return false;
    return fallback;
  }

  function pickRandomTrackIndex() {
    return Math.floor(Math.random() * TRACKS.length);
  }

  function getTrackIndex() {
    // Un brano diverso a ogni visita, ma stabile durante la lettura: si
    // sorteggia una volta per pagina e si azzera la posizione. Salvare
    // l'indice fra sessioni, come si faceva prima, condannava ogni lettore
    // a sentire per sempre l'unica traccia capitatagli la prima volta.
    var randomIndex = pickRandomTrackIndex();
    store.setItem(KEYS.index, String(randomIndex));
    store.setItem(KEYS.time, "0");
    return randomIndex;
  }

  function saveCurrentTime(audio) {
    if (!audio || !Number.isFinite(audio.currentTime)) {
      return;
    }
    store.setItem(KEYS.time, String(audio.currentTime));
  }

  function formatTrackLabel(track) {
    return track && track.title ? track.title : "Canto gregoriano";
  }

  // Credito del brano sorteggiato: autore e licenza sono obbligatori per le
  // registrazioni CC BY-SA. Gli OGG di Commons sono convertiti in MP3.
  function renderCredit(track) {
    var box = document.getElementById("gregorian-inline-credit");
    if (!box || !track) {
      return;
    }
    function link(text, href) {
      var a = document.createElement("a");
      a.href = href;
      a.textContent = text;
      return a;
    }
    box.textContent = "";
    var title = document.createElement("em");
    title.textContent = "(" + track.title + ")";
    box.appendChild(title);
    box.appendChild(document.createTextNode(" Recording: "));
    box.appendChild(link(track.artist, track.source));
    box.appendChild(document.createTextNode(", "));
    box.appendChild(
      track.licenseUrl
        ? link(track.license, track.licenseUrl)
        : document.createTextNode(track.license),
    );
    box.appendChild(
      document.createTextNode(", via Wikimedia Commons. Converted to MP3."),
    );
    box.hidden = false;
  }

  function clamp(value, min, max) {
    return Math.min(max, Math.max(min, value));
  }

  function getMode() {
    var saved = store.getItem(KEYS.mode);
    return saved === "rotate" ? "rotate" : "loop";
  }

  function injectStyles() {
    if (document.getElementById("gregorian-player-style")) {
      return;
    }

    var style = document.createElement("style");
    style.id = "gregorian-player-style";
    style.textContent =
      ".gregorian-player{position:fixed;right:14px;bottom:14px;z-index:1200;display:flex;align-items:center;gap:.5rem;background:rgba(24,20,16,.9);color:#f5ecdd;border:1px solid rgba(255,229,173,.4);border-radius:999px;padding:.45rem .65rem;box-shadow:0 8px 18px rgba(0,0,0,.28);font-family:Georgia,serif;font-size:.86rem;max-width:min(94vw,780px)}" +
      ".gregorian-player__title{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:34ch;opacity:.95}" +
      ".gregorian-player__button{appearance:none;border:1px solid rgba(255,229,173,.4);background:rgba(201,169,97,.18);color:#fff4da;border-radius:999px;padding:.28rem .58rem;font:inherit;font-weight:700;cursor:pointer}" +
      ".gregorian-player__volume{accent-color:#f4c96f;width:120px;cursor:pointer}" +
      ".gregorian-player__volume-value{min-width:3.2ch;text-align:right;font-variant-numeric:tabular-nums;color:#f7dfad}" +
      ".gregorian-player__button:hover{background:rgba(201,169,97,.3)}" +
      ".gregorian-player__button:focus-visible{outline:2px solid #f4c96f;outline-offset:2px}" +
      "@media (max-width:700px){.gregorian-player{left:10px;right:10px;bottom:10px;border-radius:14px;justify-content:space-between;flex-wrap:wrap}.gregorian-player__title{max-width:70vw;flex:1 0 100%}.gregorian-player__volume{width:100px}}";
    document.head.appendChild(style);
  }

  function createUi(trackTitle) {
    var wrap = document.createElement("div");
    wrap.className = "gregorian-player";
    wrap.setAttribute("role", "group");
    wrap.setAttribute("aria-label", "Controlli canti gregoriani");

    var title = document.createElement("span");
    title.className = "gregorian-player__title";
    title.textContent = trackTitle;

    var toggle = document.createElement("button");
    toggle.type = "button";
    toggle.className = "gregorian-player__button";
    toggle.textContent = "Attiva canti";

    var mute = document.createElement("button");
    mute.type = "button";
    mute.className = "gregorian-player__button";
    mute.textContent = "Muto";

    var mode = document.createElement("button");
    mode.type = "button";
    mode.className = "gregorian-player__button";
    mode.textContent = "Modalita: Loop";

    var volume = document.createElement("input");
    volume.type = "range";
    volume.className = "gregorian-player__volume";
    volume.min = "0";
    volume.max = "100";
    volume.step = "1";
    volume.value = "25";
    volume.setAttribute("aria-label", "Volume canti gregoriani");

    var volumeValue = document.createElement("span");
    volumeValue.className = "gregorian-player__volume-value";
    volumeValue.textContent = "25%";

    wrap.appendChild(title);
    wrap.appendChild(toggle);
    wrap.appendChild(mute);
    wrap.appendChild(mode);
    wrap.appendChild(volume);
    wrap.appendChild(volumeValue);

    document.body.appendChild(wrap);

    return {
      title: title,
      toggle: toggle,
      mute: mute,
      mode: mode,
      volume: volume,
      volumeValue: volumeValue,
    };
  }

  function initPlayer() {
    var trackIndex = getTrackIndex();
    var track = TRACKS[trackIndex];
    var shouldPlay = toBoolean(store.getItem(KEYS.enabled), false);
    var savedTime = Math.max(0, toNumber(store.getItem(KEYS.time), 0));
    var savedVolume = clamp(toNumber(store.getItem(KEYS.volume), 0.25), 0, 1);
    var savedMuted = toBoolean(store.getItem(KEYS.muted), false);
    var playMode = getMode();

    var audio = document.createElement("audio");
    audio.src = track.src;
    audio.preload = "auto";
    audio.loop = playMode === "loop";
    audio.volume = savedVolume;
    audio.muted = savedMuted;

    var inlineToggle = document.getElementById("gregorian-inline-toggle");
    var inlineVolume = document.getElementById("gregorian-inline-volume");
    if (!inlineToggle) {
      // Disable the floating player fallback: only pages with inline controls can use audio.
      return;
    }
    renderCredit(track);
    var ui;

    ui = { toggle: inlineToggle, inlineVolume: inlineVolume };
    if (audio.volume <= 0.001) {
      audio.volume = 0.25;
      store.setItem(KEYS.volume, "0.25");
    }
    if (audio.muted) {
      audio.muted = false;
      store.setItem(KEYS.muted, "false");
    }

    function refreshButtons() {
      ui.toggle.textContent = audio.paused ? "Riproduci" : "Pausa";
      if (!shouldPlay && audio.paused) {
        ui.toggle.textContent = inlineToggle ? "Attiva audio" : "Attiva canti";
      }
      if (ui.inlineVolume) {
        if (audio.muted) {
          ui.inlineVolume.textContent = "muted";
        } else {
          ui.inlineVolume.textContent =
            String(Math.round(audio.volume * 100)) + "%";
        }
      }
      if (ui.mute) {
        ui.mute.textContent = audio.muted ? "Audio" : "Muto";
      }
      if (ui.mode) {
        ui.mode.textContent =
          playMode === "loop" ? "Modalita: Loop" : "Modalita: Rotazione";
      }
    }

    audio.addEventListener("loadedmetadata", function () {
      if (savedTime > 0 && savedTime < audio.duration - 0.75) {
        audio.currentTime = savedTime;
      }
    });

    var saveTick = 0;
    audio.addEventListener("timeupdate", function () {
      var now = Date.now();
      if (now - saveTick > 1000) {
        saveTick = now;
        saveCurrentTime(audio);
      }
    });

    function attemptPlay() {
      if (!ui.volume) {
        if (audio.volume <= 0.001) {
          audio.volume = 0.25;
          store.setItem(KEYS.volume, "0.25");
        }
        if (audio.muted) {
          audio.muted = false;
          store.setItem(KEYS.muted, "false");
        }
      }

      pauseInlineAudios();
      var playPromise = audio.play();
      if (!playPromise || typeof playPromise.then !== "function") {
        return;
      }

      playPromise
        .then(function () {
          pauseInlineAudios();
          shouldPlay = true;
          store.setItem(KEYS.enabled, "true");
          refreshButtons();
        })
        .catch(function () {
          refreshButtons();
        });
    }

    ui.toggle.addEventListener("click", function () {
      if (audio.paused) {
        if (!ui.volume) {
          if (audio.volume <= 0.001) {
            audio.volume = 0.25;
            store.setItem(KEYS.volume, "0.25");
          }
          if (audio.muted) {
            audio.muted = false;
            store.setItem(KEYS.muted, "false");
          }
        }
        shouldPlay = true;
        store.setItem(KEYS.enabled, "true");
        attemptPlay();
      } else {
        audio.pause();
        store.setItem(KEYS.enabled, "false");
        shouldPlay = false;
        saveCurrentTime(audio);
        refreshButtons();
      }
    });

    if (ui.mute) {
      ui.mute.addEventListener("click", function () {
        audio.muted = !audio.muted;
        store.setItem(KEYS.muted, audio.muted ? "true" : "false");
        refreshButtons();
      });
    }

    if (ui.mode) {
      ui.mode.addEventListener("click", function () {
        playMode = playMode === "loop" ? "rotate" : "loop";
        audio.loop = playMode === "loop";
        store.setItem(KEYS.mode, playMode);
        refreshButtons();
      });
    }

    if (ui.volume) {
      ui.volume.addEventListener("input", function () {
        var level = clamp(toNumber(ui.volume.value, 25), 0, 100) / 100;
        audio.volume = level;
        ui.volumeValue.textContent = String(Math.round(level * 100)) + "%";
        if (audio.muted && level > 0) {
          audio.muted = false;
          store.setItem(KEYS.muted, "false");
        }
        refreshButtons();
      });
    }

    audio.addEventListener("volumechange", function () {
      store.setItem(KEYS.volume, String(audio.volume));
      if (ui.volume) {
        ui.volume.value = String(Math.round(audio.volume * 100));
      }
      if (ui.inlineVolume) {
        if (audio.muted) {
          ui.inlineVolume.textContent = "muted";
        } else {
          ui.inlineVolume.textContent =
            String(Math.round(audio.volume * 100)) + "%";
        }
      }
      if (ui.volumeValue) {
        var percent = String(Math.round(audio.volume * 100)) + "%";
        ui.volumeValue.textContent = percent;
      }
    });

    audio.addEventListener("ended", function () {
      if (playMode !== "rotate") {
        return;
      }

      var nextIndex = trackIndex;
      if (TRACKS.length > 1) {
        while (nextIndex === trackIndex) {
          nextIndex = pickRandomTrackIndex();
        }
      }

      trackIndex = nextIndex;
      track = TRACKS[trackIndex];
      store.setItem(KEYS.index, String(trackIndex));
      store.setItem(KEYS.time, "0");
      if (ui.title) {
        ui.title.textContent = formatTrackLabel(track);
      }
      renderCredit(track);
      audio.src = track.src;
      audio.currentTime = 0;

      if (shouldPlay) {
        attemptPlay();
      }
    });

    // Audio inline della scheda (es. Hildegard, O frondens virga): i due
    // lettori si escludono a vicenda. Se parte un <audio> del contenuto il
    // gregoriano va in pausa (senza toccare la preferenza "enabled", cosi'
    // riprende alla pagina successiva); se l'utente riattiva il gregoriano,
    // gli audio inline vanno in pausa. Nessun autoplay: si reagisce solo al
    // "play" avviato dall'utente. L'evento non risale, quindi si ascolta in
    // fase di cattura.
    // Nella direzione gregoriano -> inline non ci si affida solo all'evento
    // "play" dell'elemento del gregoriano (che non e' nel DOM): in Safari i
    // due audio si sovrapponevano. attemptPlay() mette in pausa gli audio
    // inline direttamente, prima di play() e di nuovo a promessa risolta;
    // "play" e "playing" restano come rete di sicurezza.
    function pauseInlineAudios() {
      var list = document.querySelectorAll(".entry__content audio");
      for (var i = 0; i < list.length; i++) {
        if (list[i] !== audio && !list[i].paused) {
          list[i].pause();
        }
      }
    }

    document.addEventListener(
      "play",
      function (event) {
        var target = event.target;
        if (
          !target ||
          target === audio ||
          target.tagName !== "AUDIO" ||
          !target.closest ||
          !target.closest(".entry__content")
        ) {
          return;
        }
        if (!audio.paused) {
          audio.pause();
          saveCurrentTime(audio);
          refreshButtons();
        }
      },
      true
    );

    audio.addEventListener("play", pauseInlineAudios);
    audio.addEventListener("playing", pauseInlineAudios);

    function persistBeforeLeave() {
      saveCurrentTime(audio);
    }

    window.addEventListener("pagehide", persistBeforeLeave);
    window.addEventListener("beforeunload", persistBeforeLeave);

    refreshButtons();

    if (shouldPlay) {
      attemptPlay();
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initPlayer);
  } else {
    initPlayer();
  }
})();
