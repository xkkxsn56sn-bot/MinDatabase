(() => {
  const sectionsContainer = document.getElementById("century-sections");

  if (!sectionsContainer) {
    return;
  }

  // Sections shown on the page, in order. A title is a string or an array of
  // strings and { em: "..." } parts (italic terms), built with the DOM. The JSON keeps one key per century
  // (the validator and the sort script rely on it); a section gathers the
  // centuries in `keys`, plus any artist whose optional "section" field in
  // the JSON names its id, whatever the century. `aliases` are extra anchors
  // kept for old links (#c-vii, #c-viii, ...).
  const SECTIONS = [
    {
      id: "insular",
      title: "Insular Art",
      keys: ["VII Century"],
      aliases: ["c-vii"],
    },
    {
      id: "carolingian",
      title: "Carolingian Art",
      keys: ["VIII Century", "IX Century"],
      aliases: ["c-viii", "c-ix", "c-viii-ix"],
    },
    {
      id: "ottonian-mozarabic",
      title: "Ottonian and Mozarabic Art",
      keys: ["X Century"],
      aliases: ["c-x"],
    },
    {
      id: "romanesque",
      title: "Romanesque Art",
      keys: ["XI Century", "XII Century"],
      aliases: ["c-xi", "c-xii"],
    },
    // No century of its own: filled only by the "section" field.
    { id: "byzantine", title: "Byzantine Art", keys: [] },
    {
      id: "maniera-greca",
      // "maniera\u00A0greca": no line break between the two words.
      title: [
        "From the ",
        { em: "maniera\u00A0greca" },
        " to Gothic",
      ],
      keys: ["XIII Century"],
      aliases: ["c-xiii"],
    },
    {
      id: "gothic",
      title: "Gothic Art",
      keys: ["XIV Century"],
      aliases: ["c-xiv"],
    },
  ];

  function centuryToId(centuryName) {
    return `c-${centuryName.split(" ")[0].toLowerCase()}`;
  }

  function sortArtists(artists) {
    // Same ordering as scripts/sort_artists_directory.js
    return [...artists].sort((a, b) =>
      a.name.localeCompare(b.name, "it", { sensitivity: "base" }),
    );
  }

  function planSections(data) {
    const dataKeys = Object.keys(data);
    const known = new Set(SECTIONS.flatMap((section) => section.keys));
    const sectionIds = new Set(SECTIONS.map((section) => section.id));
    const moved = new Map(SECTIONS.map((section) => [section.id, []]));
    const remaining = {};
    const plan = [];

    // Artists with a valid "section" go there; all the others, including
    // those with an unknown value, stay with their century.
    dataKeys.forEach((key) => {
      remaining[key] = data[key].filter((artist) => {
        if (artist.section === undefined) {
          return true;
        }
        if (sectionIds.has(artist.section)) {
          moved.get(artist.section).push(artist);
          return false;
        }
        console.warn(
          `artists-directory: unknown section "${artist.section}" for "${artist.name}"; kept with ${key}.`,
        );
        return true;
      });
    });

    SECTIONS.forEach((section) => {
      const artists = sortArtists([
        ...section.keys.flatMap((key) => remaining[key] || []),
        ...moved.get(section.id),
      ]);
      if (artists.length > 0) {
        plan.push({ ...section, artists });
      }
    });

    // A key missing from SECTIONS is still shown, titled as in the JSON,
    // in its JSON position, so a new century never disappears.
    dataKeys.forEach((key, index) => {
      if (known.has(key) || remaining[key].length === 0) {
        return;
      }
      console.warn(
        `artists-directory: key "${key}" has no entry in SECTIONS; shown with its JSON title.`,
      );
      const next = dataKeys.slice(index + 1).find((k) => known.has(k));
      const entry = {
        id: centuryToId(key),
        title: key,
        keys: [key],
        artists: remaining[key],
      };
      const at = next ? plan.findIndex((s) => s.keys.includes(next)) : -1;
      if (at === -1) {
        plan.push(entry);
      } else {
        plan.splice(at, 0, entry);
      }
      known.add(key);
    });

    return plan;
  }

  function appendTitle(heading, title) {
    (Array.isArray(title) ? title : [title]).forEach((part) => {
      if (typeof part === "string") {
        heading.appendChild(document.createTextNode(part));
      } else {
        const em = document.createElement("em");
        em.textContent = part.em;
        heading.appendChild(em);
      }
    });
  }

  function buildCenturySections(data) {
    const fragment = document.createDocumentFragment();

    planSections(data).forEach((entry) => {
      const section = document.createElement("section");
      section.className = "century-section";
      section.id = entry.id;

      (entry.aliases || []).forEach((alias) => {
        const anchor = document.createElement("span");
        anchor.id = alias;
        anchor.className = "century-anchor";
        section.appendChild(anchor);
      });

      const heading = document.createElement("h2");
      appendTitle(heading, entry.title);

      const list = document.createElement("ul");

      entry.artists.forEach((artist) => {
        const item = document.createElement("li");
        const link = document.createElement("a");
        link.href = artist.href;
        link.textContent = artist.name;
        item.appendChild(link);
        list.appendChild(item);
      });

      section.appendChild(heading);
      section.appendChild(list);
      fragment.appendChild(section);
    });

    sectionsContainer.replaceChildren(fragment);

    // The sections are built after load, so the browser has not yet scrolled
    // to a fragment such as #c-viii: do it now that the target exists.
    if (window.location.hash) {
      const target = document.getElementById(
        decodeURIComponent(window.location.hash.slice(1)),
      );
      if (target) {
        target.scrollIntoView();
      }
    }
  }

  function renderError() {
    sectionsContainer.innerHTML =
      '<section class="century-section"><p>Unable to load the artist directory data.</p><p>Please verify <strong>assets/data/artists-directory.json</strong> exists and is valid JSON.</p></section>';
  }

  fetch("assets/data/artists-directory.json")
    .then((response) => {
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      return response.json();
    })
    .then((data) => {
      buildCenturySections(data);
    })
    .catch(() => {
      renderError();
    });
})();
