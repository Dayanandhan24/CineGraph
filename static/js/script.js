const PLACEHOLDER_POSTER = "/static/images/posters/placeholder.png";
const ROUTES = ["discover", "network"];

let allMovies = [];
let selectedGenres = new Set();
let previousRoute = "discover";
let graphData = null;
let selectedMovieId = null;
let selectedNetworkMovieId = null;
let discoverRequestId = 0;

async function fetchJson(url, options) {
    const response = await fetch(url, options);
    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.message || "The request could not be completed.");
    }
    return data;
}

function escapeHtml(value) {
    const element = document.createElement("div");
    element.textContent = value == null ? "" : String(value);
    return element.innerHTML;
}

function posterUrl(movie) {
    if (!movie || !movie.poster_path) return PLACEHOLDER_POSTER;
    return "/" + movie.poster_path.replace(/^\/+/, "");
}

function posterMarkup(movie, extraClass = "") {
    return `<img src="${posterUrl(movie)}" alt="${escapeHtml(movie.title)} poster"
        class="movie-poster ${extraClass}" loading="lazy"
        onerror="this.onerror=null;this.src='${PLACEHOLDER_POSTER}';">`;
}

function setRoute(route, updateHash = true) {
    const normalized = ROUTES.includes(route) ? route : "discover";
    document.querySelectorAll(".app-view").forEach((view) => {
        view.classList.toggle("active", view.dataset.view === normalized);
    });
    document.querySelectorAll(".nav-item").forEach((item) => {
        item.classList.toggle("active", item.dataset.route === normalized);
    });
    if (updateHash) history.pushState({ route: normalized }, "", `#${normalized}`);
    if (normalized === "network") loadNetwork();
    window.scrollTo({ top: 0, behavior: "smooth" });
}

function createMovieCard(movie, includeReason = false) {
    const card = document.createElement("article");
    card.className = "movie-card";
    card.tabIndex = 0;
    card.dataset.movieId = movie.movie_id;

    const reason = includeReason && movie.recommendation_reason
        ? `<p class="recommendation-reason">${escapeHtml(movie.recommendation_reason)}</p>`
        : "";

    card.innerHTML = `
        <button class="card-link" type="button" aria-label="Open ${escapeHtml(movie.title)} details">
            <div class="poster-wrap">
                ${posterMarkup(movie)}
                <span class="rating-badge">★ ${Number(movie.rating).toFixed(1)}</span>
            </div>
            <div class="movie-card-body">
                <h3>${escapeHtml(movie.title)}</h3>
                ${reason}
            </div>
        </button>
    `;

    const open = () => openMovieDetail(movie.movie_id);
    card.querySelector(".card-link").addEventListener("click", open);
    card.addEventListener("keydown", (event) => {
        if (event.key === "Enter") open();
    });
    return card;
}

function renderMovieGrid(containerId, movies, includeReason = false) {
    const container = document.getElementById(containerId);
    container.replaceChildren();
    if (!movies.length) {
        container.innerHTML = '<p class="empty-message">No movies found.</p>';
        return;
    }
    movies.forEach((movie) => container.appendChild(createMovieCard(movie, includeReason)));
}

function renderUniqueMovieGrid(containerId, movies, includeReason = false, excludedMovieId = null) {
    const seen = new Set();
    const unique = movies.filter((movie) => {
        if (movie.movie_id === excludedMovieId || seen.has(movie.movie_id)) return false;
        seen.add(movie.movie_id);
        return true;
    });
    renderMovieGrid(containerId, unique, includeReason);
}

function createSelectableMovieCard(movie, onSelect) {
    const card = document.createElement("article");
    card.className = "movie-card";
    card.tabIndex = 0;
    card.dataset.movieId = movie.movie_id;
    card.innerHTML = `
        <button class="card-link" type="button" aria-label="Select ${escapeHtml(movie.title)}">
            <div class="poster-wrap">
                ${posterMarkup(movie)}
                <span class="rating-badge">★ ${Number(movie.rating).toFixed(1)}</span>
            </div>
            <div class="movie-card-body">
                <h3>${escapeHtml(movie.title)}</h3>
            </div>
        </button>
    `;
    const select = () => onSelect(movie.movie_id);
    card.querySelector(".card-link").addEventListener("click", select);
    card.addEventListener("keydown", (event) => {
        if (event.key === "Enter") select();
    });
    return card;
}

function renderSelectableMovieGrid(containerId, movies, onSelect) {
    const container = document.getElementById(containerId);
    container.replaceChildren();
    if (!movies.length) {
        container.innerHTML = '<p class="empty-message">No movies found.</p>';
        return;
    }
    movies.forEach((movie) =>
        container.appendChild(createSelectableMovieCard(movie, onSelect))
    );
}

function getGenres() {
    return [...new Set(allMovies.flatMap((movie) => movie.genres))]
        .sort((a, b) => a.localeCompare(b));
}

function renderGenreButtons() {
    const container = document.getElementById("genre-filters");
    container.replaceChildren();

    getGenres().forEach((genre) => {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "genre-button";
        button.textContent = genre;
        button.dataset.genre = genre;
        button.classList.toggle("active", selectedGenres.has(genre));
        button.setAttribute("aria-pressed", selectedGenres.has(genre) ? "true" : "false");

        button.addEventListener("click", () => {
            if (selectedGenres.has(genre)) {
                selectedGenres.delete(genre);
            } else {
                selectedGenres.add(genre);
            }
            button.classList.toggle("active", selectedGenres.has(genre));
            button.setAttribute("aria-pressed", selectedGenres.has(genre) ? "true" : "false");
            handleDiscoverState();
        });
        container.appendChild(button);
    });
}

async function handleDiscoverState() {
    const requestId = ++discoverRequestId;
    const query = document.getElementById("movie-search").value.trim();
    if (query) {
        clearSelectedMovie();
        await renderPrefixResults(query, requestId);
        return;
    }
    clearSelectedMovie();
    if (selectedGenres.size) {
        await showGenreRecommendations(requestId);
    } else {
        showAllMovies();
    }
}

async function renderPrefixResults(query, requestId) {
    const data = await fetchJson(`/api/search?q=${encodeURIComponent(query)}&limit=100`);
    if (requestId !== discoverRequestId) return;

    document.getElementById("discover-results-heading").textContent = "Matching movies";
    document.getElementById("discover-results-count").textContent =
        `${data.movies.length} result${data.movies.length === 1 ? "" : "s"}`;
    document.getElementById("discover-results-section").hidden = false;
    renderSelectableMovieGrid("discover-results", data.movies, selectDiscoverMovie);

    if (data.movies.length) {
        await renderSelectedMovieAndRecommendations(data.movies[0], requestId);
    } else {
        clearSelectedMovie();
        document.getElementById("recommendation-results").replaceChildren();
    }
}

async function showGenreRecommendations(requestId) {
    const data = await fetchJson("/api/recommendations", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            genres: [...selectedGenres],
            selected_movie_id: null,
            limit: 5
        })
    });
    if (requestId !== discoverRequestId) return;

    document.getElementById("selected-movie-section").hidden = true;
    document.getElementById("recommendation-section").hidden = false;
    document.getElementById("recommendation-count").textContent = `Top ${data.total}`;
    document.getElementById("discover-results-section").hidden = true;
    renderUniqueMovieGrid("recommendation-results", data.recommendations, true);
}

function showAllMovies() {
    discoverRequestId += 1;
    document.getElementById("selected-movie-section").hidden = true;
    document.getElementById("recommendation-section").hidden = true;
    document.getElementById("recommendation-results").replaceChildren();
    document.getElementById("discover-results-section").hidden = false;
    document.getElementById("discover-results-heading").textContent = "Latest movies";
    document.getElementById("discover-results-count").textContent = "";
    const newest = [...allMovies].sort((a, b) =>
        b.release_year - a.release_year || b.movie_id - a.movie_id
    );
    renderMovieGrid("discover-results", newest);
}

function clearSelectedMovie() {
    selectedMovieId = null;
    document.getElementById("selected-movie-section").hidden = true;
    document.getElementById("recommendation-section").hidden = true;
    document.getElementById("recommendation-results").replaceChildren();
}

async function selectDiscoverMovie(movieId) {
    const movie = allMovies.find((item) => item.movie_id === movieId);
    if (!movie) return;
    const requestId = ++discoverRequestId;
    await renderSelectedMovieAndRecommendations(movie, requestId);
}

async function renderSelectedMovieAndRecommendations(movie, requestId) {
    selectedMovieId = movie.movie_id;
    document.getElementById("selected-movie-section").hidden = false;
    document.getElementById("selected-movie-card").innerHTML = `
        <div class="selected-poster">${posterMarkup(movie)}</div>
        <div class="selected-details">
            <p class="result-kicker">Selected movie</p>
            <h2>${escapeHtml(movie.title)}</h2>
            <p>${escapeHtml(movie.release_year)} · ★ ${Number(movie.rating).toFixed(1)}</p>
            <p>${escapeHtml(movie.genres.join(" · "))}</p>
        </div>
    `;
    document.getElementById("selected-movie-card").onclick = () => openMovieDetail(movie.movie_id);

    await loadMovieRecommendations(movie.movie_id, requestId);
}

async function loadMovieRecommendations(movieId, requestId) {
    try {
        const data = await fetchJson("/api/recommendations", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                genres: [...selectedGenres],
                selected_movie_id: movieId,
                limit: 5
            })
        });
        if (requestId !== discoverRequestId) return;
        document.getElementById("recommendation-section").hidden = false;
        document.getElementById("recommendation-count").textContent = `Top ${data.total}`;
        renderUniqueMovieGrid(
            "recommendation-results",
            data.recommendations,
            true,
            movieId
        );
    } catch (error) {
        document.getElementById("recommendation-results").innerHTML =
            `<p class="empty-message">${escapeHtml(error.message)}</p>`;
    }
}

async function loadMovies() {
    const data = await fetchJson("/api/movies");
    allMovies = data.movies;
    renderGenreButtons();
    showAllMovies();
}

async function loadNetwork() {
    try {
        const data = await fetchJson("/api/graph");
        graphData = data.graph;
        if (selectedNetworkMovieId) {
            await selectNetworkMovie(selectedNetworkMovieId);
        }
    } catch (error) {
        document.getElementById("network-container").innerHTML =
            `<p class="empty-message">${escapeHtml(error.message)}</p>`;
    }
}

async function renderNetworkPrefixResults(query) {
    const data = await fetchJson(`/api/search?q=${encodeURIComponent(query)}&limit=100`);
    document.getElementById("network-search-results-section").hidden = false;
    document.getElementById("network-search-heading").textContent = "Matching movies";
    renderSelectableMovieGrid(
        "network-search-results",
        data.movies,
        selectNetworkMovie
    );
}

async function selectNetworkMovie(movieId) {
    const movie = allMovies.find((item) => item.movie_id === movieId);
    if (!movie) return;
    selectedNetworkMovieId = movieId;
    document.getElementById("network-search").value = movie.title;
    document.getElementById("network-search-results-section").hidden = true;

    const related = await fetchJson(`/api/movies/${movieId}/related`);
    drawNetwork(movie, related.movies);
}

function sharedGenres(movieId1, movieId2) {
    if (!graphData) return [];
    const edge = graphData.edges.find((item) =>
        (item.source === movieId1 && item.target === movieId2) ||
        (item.source === movieId2 && item.target === movieId1)
    );
    return edge ? edge.shared_genres : [];
}

function drawNetwork(centerMovie, relatedMovies) {
    const container = document.getElementById("network-container");
    const status = document.getElementById("network-status");
    container.hidden = false;
    status.hidden = false;
    container.replaceChildren();

    const surrounding = [...relatedMovies]
        .sort((a, b) => b.rating - a.rating || b.release_year - a.release_year)
        .slice(0, 5);

    if (!surrounding.length) {
        status.textContent = "No directly connected movies found.";
        container.innerHTML = `
            <div class="network-empty">
                ${posterMarkup(centerMovie)}
                <h2>${escapeHtml(centerMovie.title)}</h2>
                <p>${escapeHtml(centerMovie.genres.join(" · "))}</p>
            </div>`;
        container.querySelector(".network-empty").addEventListener("click", () =>
            openMovieDetail(centerMovie.movie_id)
        );
        return;
    }

    status.textContent = `Direct relationships for ${centerMovie.title}.`;

    const width = 980;
    const height = 620;
    const centerX = width / 2;
    const centerY = height / 2;
    const radius = 230;
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", `${centerMovie.title} movie relationship network`);

    const positions = {};
    surrounding.forEach((movie, index) => {
        const angle = (index / surrounding.length) * Math.PI * 2 - Math.PI / 2;
        positions[movie.movie_id] = {
            x: centerX + Math.cos(angle) * radius,
            y: centerY + Math.sin(angle) * radius
        };
    });

    const addConnection = (sourceId, targetId, genres, sourceMovie, targetMovie) => {
        const source = sourceId === centerMovie.movie_id
            ? { x: centerX, y: centerY }
            : positions[sourceId];
        const target = targetId === centerMovie.movie_id
            ? { x: centerX, y: centerY }
            : positions[targetId];
        if (!source || !target) return;

        const line = document.createElementNS("http://www.w3.org/2000/svg", "line");
        line.setAttribute("x1", source.x);
        line.setAttribute("y1", source.y);
        line.setAttribute("x2", target.x);
        line.setAttribute("y2", target.y);
        line.setAttribute("class", "network-line");
        line.setAttribute("tabindex", "0");
        line.setAttribute("role", "button");

        const showShared = () => {
            svg.querySelectorAll(".network-line").forEach((item) => item.classList.remove("selected"));
            line.classList.add("selected");
            status.textContent = `${sourceMovie.title} and ${targetMovie.title} share ${genres.join(", ")}.`;
        };
        line.addEventListener("click", showShared);
        line.addEventListener("keydown", (event) => {
            if (event.key === "Enter") showShared();
        });
        svg.appendChild(line);
    };

    surrounding.forEach((movie) => {
        addConnection(
            centerMovie.movie_id,
            movie.movie_id,
            sharedGenres(centerMovie.movie_id, movie.movie_id),
            centerMovie,
            movie
        );
    });

    surrounding.forEach((movie, index) => {
        for (let nextIndex = index + 1; nextIndex < surrounding.length; nextIndex += 1) {
            const nextMovie = surrounding[nextIndex];
            const genres = sharedGenres(movie.movie_id, nextMovie.movie_id);
            if (genres.length) {
                addConnection(
                    movie.movie_id,
                    nextMovie.movie_id,
                    genres,
                    movie,
                    nextMovie
                );
            }
        }
    });

    const createNode = (movie, x, y, isCenter) => {
        const group = document.createElementNS("http://www.w3.org/2000/svg", "g");
        group.setAttribute("class", isCenter ? "network-node central" : "network-node");
        group.setAttribute("transform", `translate(${x} ${y})`);
        group.setAttribute("tabindex", "0");
        group.setAttribute("role", "button");
        group.setAttribute("aria-label", `${movie.title}. Open movie details.`);

        const frame = document.createElementNS("http://www.w3.org/2000/svg", "rect");
        frame.setAttribute("x", isCenter ? "-60" : "-50");
        frame.setAttribute("y", isCenter ? "-60" : "-50");
        frame.setAttribute("width", isCenter ? "120" : "100");
        frame.setAttribute("height", isCenter ? "120" : "100");
        frame.setAttribute("rx", "18");
        frame.setAttribute("class", "network-node-frame");
        group.appendChild(frame);

        const image = document.createElementNS("http://www.w3.org/2000/svg", "image");
        image.setAttribute("x", isCenter ? "-56" : "-46");
        image.setAttribute("y", isCenter ? "-56" : "-46");
        image.setAttribute("width", isCenter ? "112" : "92");
        image.setAttribute("height", isCenter ? "112" : "92");
        image.setAttribute("preserveAspectRatio", "xMidYMid slice");
        image.setAttribute("href", posterUrl(movie));
        group.appendChild(image);

        const title = movie.title.length > 24 ? movie.title.slice(0, 23) + "…" : movie.title;
        const titleText = document.createElementNS("http://www.w3.org/2000/svg", "text");
        titleText.setAttribute("text-anchor", "middle");
        titleText.setAttribute("y", isCenter ? "82" : "70");
        titleText.setAttribute("class", "network-node-title");
        titleText.textContent = title;
        group.appendChild(titleText);

        const ratingText = document.createElementNS("http://www.w3.org/2000/svg", "text");
        ratingText.setAttribute("text-anchor", "middle");
        ratingText.setAttribute("y", isCenter ? "101" : "89");
        ratingText.setAttribute("class", "network-node-meta");
        ratingText.textContent = `★ ${Number(movie.rating).toFixed(1)} · ${movie.release_year}`;
        group.appendChild(ratingText);

        const genreText = document.createElementNS("http://www.w3.org/2000/svg", "text");
        genreText.setAttribute("text-anchor", "middle");
        genreText.setAttribute("y", isCenter ? "118" : "106");
        genreText.setAttribute("class", "network-node-meta");
        const genres = movie.genres.join(" · ");
        genreText.textContent = genres.length > 36 ? genres.slice(0, 35) + "…" : genres;
        group.appendChild(genreText);

        const open = () => {
            if (isCenter) {
                openMovieDetail(movie.movie_id);
            } else {
                selectNetworkMovie(movie.movie_id);
            }
        };
        group.addEventListener("click", open);
        group.addEventListener("keydown", (event) => {
            if (event.key === "Enter") open();
        });
        svg.appendChild(group);
    };

    createNode(centerMovie, centerX, centerY, true);
    surrounding.forEach((movie) => {
        createNode(movie, positions[movie.movie_id].x, positions[movie.movie_id].y, false);
    });

    container.appendChild(svg);
}

async function openMovieDetail(movieId) {
    previousRoute = document.querySelector(".app-view.active")?.dataset.view || "discover";
    const data = await fetchJson(`/api/movies/${movieId}`);
    const related = await fetchJson(`/api/movies/${movieId}/related`);
    const movie = data.movie;

    const content = document.getElementById("detail-content");
    content.innerHTML = `
        <div class="detail-layout">
            <div class="detail-poster">${posterMarkup(movie)}</div>
            <div class="detail-info">
                <p class="result-kicker">Movie details</p>
                <h1 id="detail-title">${escapeHtml(movie.title)}</h1>
                <div class="detail-meta">
                    <span>${escapeHtml(movie.release_year)}</span>
                    <span>★ ${Number(movie.rating).toFixed(1)}</span>
                </div>
                <p class="detail-genres">${escapeHtml(movie.genres.join(" · "))}</p>
                <h2>Related movies</h2>
                <div class="detail-related">
                    ${related.movies.slice(0, 8).map((item) => `
                        <button type="button" class="detail-related-card" data-detail-id="${item.movie_id}">
                            ${posterMarkup(item)}
                            <span>${escapeHtml(item.title)}</span>
                        </button>
                    `).join("") || '<p class="empty-message">No related movies.</p>'}
                </div>
            </div>
        </div>`;

    content.querySelectorAll("[data-detail-id]").forEach((button) => {
        button.addEventListener("click", () => openMovieDetail(Number(button.dataset.detailId)));
    });
    document.getElementById("movie-detail").classList.add("open");
    document.getElementById("movie-detail").setAttribute("aria-hidden", "false");
    document.body.classList.add("detail-open");
}

function closeMovieDetail() {
    document.getElementById("movie-detail").classList.remove("open");
    document.getElementById("movie-detail").setAttribute("aria-hidden", "true");
    document.body.classList.remove("detail-open");
    setRoute(previousRoute, true);
}

document.addEventListener("DOMContentLoaded", () => {
    loadMovies().catch((error) => {
        document.getElementById("discover-results").innerHTML =
            `<p class="empty-message">${escapeHtml(error.message)}</p>`;
    });

    document.querySelectorAll(".nav-item").forEach((item) => {
        item.addEventListener("click", () => setRoute(item.dataset.route));
    });
    document.getElementById("movie-search").addEventListener("input", (event) =>
        handleDiscoverState()
    );

    document.getElementById("network-search").addEventListener("input", async (event) => {
        const query = event.target.value.trim();
        if (!query) {
            selectedNetworkMovieId = null;
            document.getElementById("network-search-results-section").hidden = false;
            document.getElementById("network-search-heading").textContent = "Choose a movie";
            document.getElementById("network-search-results").replaceChildren();
            document.getElementById("network-status").hidden = true;
            document.getElementById("network-container").hidden = true;
            return;
        }
        await renderNetworkPrefixResults(query);
    });

    document.getElementById("detail-close").addEventListener("click", closeMovieDetail);
    document.querySelector(".detail-backdrop").addEventListener("click", closeMovieDetail);
    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && document.getElementById("movie-detail").classList.contains("open")) {
            closeMovieDetail();
        }
    });

    const route = location.hash.replace("#", "");
    setRoute(ROUTES.includes(route) ? route : "discover", false);
});

window.addEventListener("popstate", () => {
    const route = location.hash.replace("#", "");
    setRoute(ROUTES.includes(route) ? route : "discover", false);
});
