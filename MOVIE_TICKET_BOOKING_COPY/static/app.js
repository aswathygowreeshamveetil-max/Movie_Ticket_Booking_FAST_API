const state = { movies: [], theaters: [], shows: [], seats: [], selectedShow: null, selectedSeatIds: [], user: null };

async function api(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: options.body ? { "Content-Type": "application/json", ...options.headers } : options.headers
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "Something went wrong");
  return data;
}

function toast(message) {
  const el = document.getElementById("toast");
  el.textContent = message;
  el.classList.add("show");
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => el.classList.remove("show"), 3200);
}

function showSuccessModal(title, message) {
  document.getElementById("success-modal-title").textContent = title;
  document.getElementById("success-modal-message").textContent = message;
  const modal = document.getElementById("success-modal");
  modal.classList.add("open");
  modal.setAttribute("aria-hidden", "false");
  document.getElementById("success-modal-close").focus();
  toast(`${title}: ${message}`);
  window.alert(`${title}\n${message}`);
}

function closeSuccessModal() {
  const modal = document.getElementById("success-modal");
  modal.classList.remove("open");
  modal.setAttribute("aria-hidden", "true");
}

document.getElementById("success-modal-close").addEventListener("click", closeSuccessModal);
document.querySelector(".success-modal-backdrop").addEventListener("click", closeSuccessModal);

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, char => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;"
  })[char]);
}

function formatTime(value) {
  const [hour, minute] = value.slice(0, 5).split(":").map(Number);
  const suffix = hour >= 12 ? "PM" : "AM";
  return `${hour % 12 || 12}:${String(minute).padStart(2, "0")} ${suffix}`;
}

function formatDate(value) {
  return new Intl.DateTimeFormat("en-IN", { day: "numeric", month: "short", year: "numeric" })
    .format(new Date(`${value}T00:00:00`));
}

function formatMoney(value) {
  return new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 }).format(value);
}

function showView(view) {
  if (state.user?.role === "ADMIN" && view !== "manage") view = "manage";
  if (state.user?.role === "USER" && view === "manage") view = "movies";
  document.querySelectorAll(".view").forEach(el => el.classList.toggle("active", el.id === `${view}-view`));
  document.querySelectorAll(".nav-link").forEach(el => el.classList.toggle("active", el.dataset.view === view));
  window.scrollTo({ top: 0, behavior: "smooth" });
  if (view === "shows") loadShows();
  if (view === "bookings") loadBookings();
  if (view === "manage") loadManageOptions();
}

async function loadCatalog() {
  try {
    const [movies, theaters, shows] = await Promise.all([
      api("/movies/"), api("/theaters/"), api("/shows/")
    ]);
    state.movies = movies;
    state.theaters = theaters;
    state.shows = shows;
    renderMovies();
    populateFilters();
    populateManageOptions();
  } catch (error) {
    toast(error.message);
  }
}

function posterAccent(index) {
  const colors = [
    "rgba(239,51,64,.28)", "rgba(6, 5, 86, 0.28)", "rgba(235,174,78,.24)",
    "rgba(39,174,145,.24)", "rgba(192,86,219,.25)"
  ];
  return colors[index % colors.length];
}

function renderMovies(query = "") {
  const grid = document.getElementById("movie-grid");
  const filtered = state.movies.filter(movie =>
    `${movie.title} ${movie.language}`.toLowerCase().includes(query.toLowerCase())
  );
  if (!filtered.length) {
    grid.innerHTML = `<div class="empty-state">No movies match your search.</div>`;
    return;
  }
  grid.innerHTML = filtered.map((movie, index) => `
    <article class="movie-card" style="--accent:${posterAccent(index)}">
      <span class="language">${escapeHtml(movie.language)}</span>
      <h3>${escapeHtml(movie.title)}</h3>
      <p>${escapeHtml(movie.description || "A new cinematic experience")} · ${movie.duration} min</p>
      <div class="card-actions">
        <span class="p-meta">${formatDate(movie.release_date)}</span>
        <button class="text-button" data-book-movie="${movie.id}">View shows →</button>
      </div>
    </article>
  `).join("");
  if (state.movies[0]) document.getElementById("featured-title").textContent = state.movies[0].title;
}

function populateFilters() {
  document.getElementById("show-movie-filter").innerHTML =
    `<option value="">All movies</option>` +
    state.movies.map(movie => `<option value="${movie.id}">${escapeHtml(movie.title)}</option>`).join("");
  document.getElementById("show-theater-filter").innerHTML =
    `<option value="">All theaters</option>` +
    state.theaters.map(theater => `<option value="${theater.id}">${escapeHtml(theater.name)}</option>`).join("");
  renderShows();
}

async function loadShows() {
  await loadCatalog();
  renderShows();
}

function renderShows() {
  const movieFilter = document.getElementById("show-movie-filter").value;
  const theaterFilter = document.getElementById("show-theater-filter").value;
  const filtered = state.shows.filter(show =>
    (!movieFilter || show.movie_id === Number(movieFilter)) &&
    (!theaterFilter || show.theater_id === Number(theaterFilter))
  );
  const grid = document.getElementById("shows-grid");
  if (!filtered.length) {
    grid.innerHTML = `<div class="empty-state">No shows available for this selection.</div>`;
    return;
  }
  grid.innerHTML = filtered.map(show => {
    const movie = state.movies.find(item => item.id === show.movie_id);
    const theater = state.theaters.find(item => item.id === show.theater_id);
    return `
      <article class="show-card">
        <div>
          <h3>${escapeHtml(movie?.title || `Movie #${show.movie_id}`)}</h3>
          <p>${escapeHtml(theater?.name || `Theater #${show.theater_id}`)}</p>
          <p>${escapeHtml(theater?.location || "")} · ${formatDate(show.show_date)}</p>
        </div>
        <div class="show-time">
          <strong>${formatTime(show.show_time)}</strong>
          <span>${formatMoney(show.ticket_price)}</span>
          <button class="primary-button" data-open-show="${show.id}">Select</button>
        </div>
      </article>
    `;
  }).join("");
}

async function openBooking(showId) {
  let show = state.shows.find(item => item.id === showId);
  if (!show) {
    show = await api(`/shows/${showId}`);
  }
  state.selectedShow = show;
  state.selectedSeatIds = [];
  const movie = state.movies.find(item => item.id === show.movie_id);
  const theater = state.theaters.find(item => item.id === show.theater_id);
  document.getElementById("modal-show-title").textContent = movie?.title || "Select seats";
  document.getElementById("modal-show-meta").innerHTML =
    `${escapeHtml(theater?.name || "")}<br>${formatDate(show.show_date)} · ${formatTime(show.show_time)}`;

  try {
    state.seats = await api(`/shows/${showId}/seats`);
  } catch (error) {
    toast(error.message);
    return;
  }
  renderSeatMap();
  document.getElementById("booking-step-select").classList.remove("hidden");
  document.getElementById("booking-step-details").classList.add("hidden");
  document.getElementById("booking-step-success").classList.add("hidden");
  document.getElementById("booking-modal").classList.add("open");
  document.getElementById("booking-modal").setAttribute("aria-hidden", "false");
}

function renderSeatMap() {
  if (!state.seats.length) {
    document.getElementById("seat-map").innerHTML =
      `<div class="empty-state">No seats have been added for this show.</div>`;
  } else {
    const sorted = [...state.seats].sort((a, b) => a.seat_number.localeCompare(b.seat_number, undefined, { numeric: true }));
    document.getElementById("seat-map").innerHTML = sorted.map(seat =>
      `<button class="seat ${seat.status === "AVAILABLE" ? "available" : "booked"}"
        ${seat.status !== "AVAILABLE" ? "disabled" : ""}
        data-seat-id="${seat.id}"
        aria-label="Seat ${escapeHtml(seat.seat_number)}, ${seat.status}"
        title="${escapeHtml(seat.seat_number)}"></button>`
    ).join("");
  }
  updateBookingSummary();
}

function updateBookingSummary() {
  const count = state.selectedSeatIds.length;
  const total = count * state.selectedShow.ticket_price;
  document.getElementById("selected-count").textContent = `${count} seat${count === 1 ? "" : "s"}`;
  document.getElementById("selected-total").textContent = formatMoney(total);
  document.getElementById("checkout-total").textContent = formatMoney(total);
  document.getElementById("continue-booking").disabled = count === 0;
}

async function loadBookings() {
  try {
    const bookings = await api("/bookings/");
    const grid = document.getElementById("bookings-list");
    if (!bookings.length) {
      grid.innerHTML = `<div class="empty-state">You have no bookings yet.</div>`;
      return;
    }
    grid.innerHTML = [...bookings].reverse().map(booking => {
      const show = state.shows.find(item => item.id === booking.show_id);
      const movie = show ? state.movies.find(item => item.id === show.movie_id) : null;
      const status = booking.status.toLowerCase();
      return `
        <article class="booking-card">
          <div class="booking-id">#${booking.id}</div>
          <div>
            <h3>${escapeHtml(movie?.title || `Show #${booking.show_id}`)}</h3>
            <p>${escapeHtml(booking.customer_name)} · ${escapeHtml(booking.email)}</p>
            <p>${show ? `${formatDate(show.show_date)} · ${formatTime(show.show_time)}` : ""}</p>
          </div>
          <div>
            <span class="status ${status}">${escapeHtml(booking.status)}</span>
            ${booking.status !== "CANCELLED"
              ? `<button class="cancel-button" data-cancel="${booking.id}">Cancel</button>`
              : ""}
            <strong>${formatMoney(booking.total_amount)}</strong>
          </div>
        </article>
      `;
    }).join("");
  } catch (error) {
    toast(error.message);
  }
}

function populateManageOptions() {
  const movieOptions = state.movies.map(movie => `<option value="${movie.id}">${escapeHtml(movie.title)}</option>`).join("");
  const theaterOptions = state.theaters.map(theater => `<option value="${theater.id}">${escapeHtml(theater.name)}</option>`).join("");
  const showOptions = state.shows.map(show => {
    const movie = state.movies.find(item => item.id === show.movie_id);
    return `<option value="${show.id}">${escapeHtml(movie?.title || `Show ${show.id}`)} · ${formatDate(show.show_date)} · ${formatTime(show.show_time)}</option>`;
  }).join("");
  document.querySelector("#show-form select[name='movie_id']").innerHTML = movieOptions;
  document.querySelector("#show-form select[name='theater_id']").innerHTML = theaterOptions;
  document.querySelector("#seat-form select[name='show_id']").innerHTML = showOptions;
}

async function loadManageOptions() {
  await loadCatalog();
  populateManageOptions();
}

document.querySelectorAll("[data-view]").forEach(button =>
  button.addEventListener("click", () => showView(button.dataset.view))
);
document.getElementById("explore-shows").addEventListener("click", () => showView("shows"));
document.getElementById("movie-search").addEventListener("input", event => renderMovies(event.target.value));
document.getElementById("show-movie-filter").addEventListener("change", renderShows);
document.getElementById("show-theater-filter").addEventListener("change", renderShows);

document.addEventListener("click", async event => {
  const movieButton = event.target.closest("[data-book-movie]");
  if (movieButton) {
    document.getElementById("show-movie-filter").value = movieButton.dataset.bookMovie;
    showView("shows");
  }
  const showButton = event.target.closest("[data-open-show]");
  if (showButton) openBooking(Number(showButton.dataset.openShow));
  const seat = event.target.closest("[data-seat-id]");
  if (seat && !seat.disabled) {
    const seatId = Number(seat.dataset.seatId);
    if (state.selectedSeatIds.includes(seatId)) {
      state.selectedSeatIds = state.selectedSeatIds.filter(id => id !== seatId);
      seat.classList.remove("selected");
    } else {
      state.selectedSeatIds.push(seatId);
      seat.classList.add("selected");
    }
    updateBookingSummary();
  }
  const cancelButton = event.target.closest("[data-cancel]");
  if (cancelButton) {
    if (!confirm("Cancel this booking and release the seats?")) return;
    try {
      await api(`/bookings/${cancelButton.dataset.cancel}/cancel`, { method: "PUT" });
      toast("Booking cancelled successfully");
      loadBookings();
    } catch (error) {
      toast(error.message);
    }
  }
});

document.querySelector(".modal-close").addEventListener("click", () =>
  document.getElementById("booking-modal").classList.remove("open"));
document.querySelector(".modal-backdrop").addEventListener("click", () =>
  document.getElementById("booking-modal").classList.remove("open"));

document.getElementById("continue-booking").addEventListener("click", () => {
  document.getElementById("booking-step-select").classList.add("hidden");
  document.getElementById("booking-step-details").classList.remove("hidden");
});

document.getElementById("booking-form").addEventListener("submit", async event => {
  event.preventDefault();
  const submitButton = event.currentTarget.querySelector("button[type='submit']");
  submitButton.disabled = true;
  submitButton.textContent = "Processing...";
  const formData = new FormData(event.currentTarget);
  try {
    const booking = await api("/bookings/", {
      method: "POST",
      body: JSON.stringify({
        show_id: state.selectedShow.id,
        customer_name: formData.get("customer_name"),
        email: formData.get("email"),
        seat_ids: state.selectedSeatIds
      })
    });
    const payment = await api("/payments/", {
      method: "POST",
      body: JSON.stringify({ booking_id: booking.id })
    });
    await api("/payments/webhook/", {
      method: "POST",
      body: JSON.stringify({
        transaction_id: payment.transaction_id,
        payment_status: "SUCCESS"
      })
    });
    const movie = state.movies.find(item => item.id === state.selectedShow.movie_id);
    document.getElementById("booking-step-details").classList.add("hidden");
    document.getElementById("booking-step-success").classList.remove("hidden");
    document.getElementById("success-message").textContent =
      `Booking #${booking.id} for ${movie?.title || "your show"} is confirmed.`;
    toast("Payment confirmed");
    event.currentTarget.reset();
  } catch (error) {
    toast(error.message);
  } finally {
    submitButton.disabled = false;
    submitButton.textContent = "Reserve & pay";
  }
});

document.getElementById("view-booking").addEventListener("click", () => {
  document.getElementById("booking-modal").classList.remove("open");
  showView("bookings");
});

document.querySelectorAll(".manage-tab").forEach(tab => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".manage-tab").forEach(item => item.classList.toggle("active", item === tab));
    document.querySelectorAll(".manage-form").forEach(form => form.classList.remove("active"));
    document.getElementById(`${tab.dataset.manage}-form`).classList.add("active");
  });
});

function setSubmitting(form, text, readyText) {
  const button = form.querySelector("button[type='submit']");
  button.disabled = true;
  button.textContent = text;
  return () => {
    button.disabled = false;
    button.textContent = readyText;
  };
}

document.getElementById("movie-form").addEventListener("submit", async event => {
  event.preventDefault();
  const restore = setSubmitting(event.currentTarget, "Adding...", "Add movie");
  try {
    const data = Object.fromEntries(new FormData(event.currentTarget));
    data.duration = Number(data.duration);
    const movie = await api("/movies/", { method: "POST", body: JSON.stringify(data) });
    event.currentTarget.reset();
    showSuccessModal(
      "Movie added successfully",
      `${movie.title} has been added to the cinema catalog.`
    );
    await loadCatalog();
  } catch (error) {
    toast(error.message);
  } finally {
    restore();
  }
});

document.getElementById("theater-form").addEventListener("submit", async event => {
  event.preventDefault();
  const restore = setSubmitting(event.currentTarget, "Adding...", "Add theater");
  try {
    const data = Object.fromEntries(new FormData(event.currentTarget));
    await api("/theaters/", { method: "POST", body: JSON.stringify(data) });
    event.currentTarget.reset();
    toast("Theater added successfully");
    await loadCatalog();
  } catch (error) {
    toast(error.message);
  } finally {
    restore();
  }
});

document.getElementById("show-form").addEventListener("submit", async event => {
  event.preventDefault();
  const restore = setSubmitting(event.currentTarget, "Creating...", "Create show");
  try {
    const data = Object.fromEntries(new FormData(event.currentTarget));
    data.movie_id = Number(data.movie_id);
    data.theater_id = Number(data.theater_id);
    data.ticket_price = Number(data.ticket_price);
    await api("/shows/", { method: "POST", body: JSON.stringify(data) });
    event.currentTarget.reset();
    toast("Show created successfully");
    await loadCatalog();
  } catch (error) {
    toast(error.message);
  } finally {
    restore();
  }
});

document.getElementById("seat-form").addEventListener("submit", async event => {
  event.preventDefault();
  const restore = setSubmitting(event.currentTarget, "Adding...", "Add seats");
  try {
    const data = Object.fromEntries(new FormData(event.currentTarget));
    const showId = Number(data.show_id);
    const seats = data.seat_numbers.split(",").map(seat => seat.trim()).filter(Boolean);
    if (!seats.length) throw new Error("Enter at least one seat number");
    let added = 0;
    for (const seatNumber of seats) {
      try {
        await api("/seats/", {
          method: "POST",
          body: JSON.stringify({ show_id: showId, seat_number: seatNumber })
        });
        added++;
      } catch (error) {
        if (!error.message.includes("already exists")) throw error;
      }
    }
    event.currentTarget.reset();
    toast(`${added} seat${added === 1 ? "" : "s"} added`);
  } catch (error) {
    toast(error.message);
  } finally {
    restore();
  }
});

document.querySelectorAll(".auth-tab").forEach(tab => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".auth-tab").forEach(item => item.classList.toggle("active", item === tab));
    document.querySelectorAll(".auth-form").forEach(form => form.classList.remove("active"));
    document.getElementById(`${tab.dataset.authTab}-form`).classList.add("active");
  });
});

async function setAuthenticatedUser(user) {
  state.user = user;
  document.getElementById("auth-screen").classList.add("hidden");
  document.getElementById("account-menu").classList.remove("hidden");
  document.getElementById("account-name").textContent =
    `${user.name}${user.role === "ADMIN" ? " · Admin" : ""}`;
  const brand = document.querySelector(".brand");
  document.querySelectorAll(".nav-link").forEach(button => {
    if (user.role === "ADMIN") {
      button.classList.toggle("hidden", button.dataset.view !== "manage");
    } else {
      button.classList.toggle("hidden", button.dataset.view === "manage");
    }
  });
  brand.dataset.view = user.role === "ADMIN" ? "manage" : "movies";
  await loadCatalog();
  showView(user.role === "ADMIN" ? "manage" : "movies");
}

async function initializeAuth() {
  try {
    const user = await api("/auth/me");
    const path = window.location.pathname;
    if (path === "/login" || path === "/") {
      state.user = null;
      document.getElementById("auth-screen").classList.remove("hidden");
      return;
    }
    if (path === "/admin") {
      if (user.role !== "ADMIN") {
        window.location.replace("/user");
        return;
      }
      await setAuthenticatedUser(user);
      showView("manage");
      return;
    }
    if (path === "/user" || path === "/dashboard") {
      if (user.role !== "USER") {
        window.location.replace("/admin");
        return;
      }
      await setAuthenticatedUser(user);
      showView("movies");
      return;
    }
    if (user.role === "ADMIN") {
      window.location.replace("/admin");
    } else {
      window.location.replace("/user");
    }
  } catch (error) {
    document.getElementById("auth-screen").classList.remove("hidden");
    if (window.location.pathname !== "/login" && window.location.pathname !== "/") {
      window.location.replace("/login");
    }
  }
}

document.getElementById("login-form").addEventListener("submit", async event => {
  event.preventDefault();
  const button = event.currentTarget.querySelector("button[type='submit']");
  button.disabled = true;
  button.textContent = "Logging in...";
  try {
    const data = Object.fromEntries(new FormData(event.currentTarget));
    const user = await api("/auth/login", {
      method: "POST",
      body: JSON.stringify(data)
    });
    window.location.replace(user.role === "ADMIN" ? "/admin" : "/user");
  } catch (error) {
    toast(error.message);
    button.textContent = "Log in";
  } finally {
    if (!window.location.pathname.includes("/admin") && !window.location.pathname.includes("/user")) {
      button.disabled = false;
    }
  }
});

document.getElementById("register-form").addEventListener("submit", async event => {
  event.preventDefault();
  const button = event.currentTarget.querySelector("button");
  button.disabled = true;
  try {
    const data = Object.fromEntries(new FormData(event.currentTarget));
    await api("/auth/register", {
      method: "POST",
      body: JSON.stringify(data)
    });
    const registeredEmail = data.email;
    event.currentTarget.reset();
    document.querySelectorAll(".auth-tab").forEach(item =>
      item.classList.toggle("active", item.dataset.authTab === "login")
    );
    document.querySelectorAll(".auth-form").forEach(form => form.classList.remove("active"));
    document.getElementById("login-form").classList.add("active");
    document.querySelector("#login-form input[name='email']").value = registeredEmail;
    toast("Registration successful. Please log in.");
  } catch (error) {
    toast(error.message);
  } finally {
    button.disabled = false;
  }
});

document.getElementById("logout-button").addEventListener("click", async () => {
  try {
    await api("/auth/logout", { method: "POST" });
  } catch (error) {
    toast(error.message);
  }
  state.user = null;
  document.getElementById("auth-screen").classList.remove("hidden");
  document.getElementById("account-menu").classList.add("hidden");
  window.location.replace("/login");
});

initializeAuth();
