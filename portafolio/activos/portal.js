"use strict";
(() => {
  const tarjetas = document.getElementById("tarjetas");
  const busqueda = document.getElementById("buscar");
  const botones = Array.from(document.querySelectorAll("[data-filtro]"));
  const cuenta = document.getElementById("cuenta");
  const normalizar = valor => valor.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  let filtro = "Todos";
  function renderizar() {
    if (!tarjetas || !window.CATALOGO) return;
    const termino = normalizar(busqueda.value.trim());
    const visibles = window.CATALOGO.proyectos.filter(p =>
      (filtro === "Todos" || p.dominio === filtro) &&
      normalizar(`${p.id} ${p.titulo} ${p.resumen} ${p.dominio}`).includes(termino));
    tarjetas.replaceChildren();
    for (const proyecto of visibles) {
      const enlace = document.createElement("a");
      enlace.className = `tarjeta${proyecto.id === "P003" ? " caso" : ""}`;
      enlace.href = `vistas/${proyecto.ruta}/README.md.html`;
      enlace.setAttribute("aria-label", `${proyecto.id}: ${proyecto.titulo}. Abrir documentación.`);
      const cab = document.createElement("div"); cab.className = "tarjeta-cab";
      const id = document.createElement("b"); id.textContent = proyecto.id;
      const dominio = document.createElement("span"); dominio.textContent = proyecto.dominio;
      cab.append(id, dominio);
      const titulo = document.createElement("h3"); titulo.textContent = proyecto.titulo;
      const resumen = document.createElement("p"); resumen.textContent = proyecto.resumen;
      const pie = document.createElement("div"); pie.className = "tarjeta-pie";
      const nivel = document.createElement("span"); nivel.textContent = `${proyecto.nivel.toUpperCase()} · VER PROYECTO`;
      const flecha = document.createElement("i"); flecha.textContent = "↗"; flecha.setAttribute("aria-hidden", "true");
      pie.append(nivel, flecha); enlace.append(cab, titulo, resumen, pie); tarjetas.append(enlace);
    }
    if (!visibles.length) {
      const vacio = document.createElement("p"); vacio.className = "vacio";
      vacio.textContent = "No hay proyectos con ese criterio. Prueba otra búsqueda o selecciona Todos.";
      tarjetas.append(vacio);
    }
    cuenta.textContent = `${visibles.length} ${visibles.length === 1 ? "proyecto" : "proyectos"} · ${filtro === "Todos" ? "edición 2026.12" : filtro}`;
  }
  if (tarjetas) {
    busqueda.addEventListener("input", renderizar);
    for (const boton of botones) boton.addEventListener("click", () => {
      filtro = boton.dataset.filtro;
      for (const otro of botones) { const activo = otro === boton; otro.classList.toggle("activo", activo); otro.setAttribute("aria-pressed", String(activo)); }
      renderizar();
    });
    renderizar();
  }
  const movimiento = document.getElementById("movimiento");
  if (movimiento) {
    const reducido = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let pausado = reducido;
    movimiento.disabled = reducido;
    const actualizar = () => {
      document.body.classList.toggle("sin-movimiento", pausado);
      movimiento.setAttribute("aria-pressed", String(pausado));
      movimiento.setAttribute("title", reducido ? "Movimiento reducido por preferencia del sistema" : pausado ? "Activar animaciones" : "Pausar animaciones");
      movimiento.innerHTML = pausado ? '<span aria-hidden="true">></span> Movimiento' : '<span aria-hidden="true">II</span> Movimiento';
    };
    movimiento.addEventListener("click", () => { pausado = !pausado; actualizar(); });
    actualizar();
  }
})();
