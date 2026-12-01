(function () {
  "use strict";

  var RESUMEN_CAMPOS = ["total", "aprobadas", "desviaciones", "errores", "pendientes", "con_ajuste"];

  function $(id) { return document.getElementById(id); }

  function limpiar(nodo) {
    while (nodo.firstChild) nodo.removeChild(nodo.firstChild);
  }

  function celda(fila, texto, clase) {
    var td = document.createElement("td");
    td.textContent = texto === null || texto === undefined ? "" : String(texto);
    if (clase) td.className = clase;
    fila.appendChild(td);
    return td;
  }

  function mensajeError(resp) {
    return resp.json().then(function (body) { return body.error || ("Error " + resp.status); },
      function () { return "Error " + resp.status; });
  }

  function pedir(url, opciones) {
    return fetch(url, opciones).then(function (resp) {
      if (!resp.ok) return mensajeError(resp).then(function (m) { throw new Error(m); });
      return resp.json();
    });
  }

  function enviarJson(url, metodo, cuerpo) {
    return pedir(url, {
      method: metodo,
      headers: { "Content-Type": "application/json" },
      body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo)
    });
  }

  function mostrar(id, texto) {
    $(id).textContent = texto;
  }

  function renderResumen(resumen) {
    RESUMEN_CAMPOS.forEach(function (campo) {
      var nodo = document.querySelector('#resumen [data-campo="' + campo + '"]');
      if (nodo) nodo.textContent = resumen[campo];
    });
  }

  function renderPruebas(pruebas) {
    var tbody = $("tabla-pruebas").querySelector("tbody");
    limpiar(tbody);
    pruebas.forEach(function (p) {
      var fila = document.createElement("tr");
      if (p.estado === "ERROR" || p.estado === "DESVIACION") fila.className = "fuera-rango";
      celda(fila, p.codigo);
      celda(fila, p.descripcion);
      celda(fila, p.resultado_esperado);
      celda(fila, p.resultado_obtenido);
      celda(fila, etiquetaEstado(p.estado), "estado-" + p.estado);
      celda(fila, p.observacion);
      celda(fila, p.ajuste);
      tbody.appendChild(fila);
    });
  }

  function etiquetaEstado(estado) {
    return { PENDIENTE: "Pendiente", APROBADA: "Aprobada", DESVIACION: "Desviación", ERROR: "Error" }[estado] || estado;
  }

  function llenarSelect(id, pruebas, filtro) {
    var select = $(id);
    var previa = select.value;
    limpiar(select);
    pruebas.filter(filtro).forEach(function (p) {
      var opt = document.createElement("option");
      opt.value = p.id;
      opt.textContent = p.codigo + " · " + etiquetaEstado(p.estado);
      select.appendChild(opt);
    });
    if (previa) select.value = previa;
  }

  function cargar() {
    return Promise.all([pedir("/api/pruebas"), pedir("/api/pruebas/resumen")]).then(function (res) {
      var pruebas = res[0];
      renderPruebas(pruebas);
      renderResumen(res[1]);
      llenarSelect("res-prueba", pruebas, function () { return true; });
      llenarSelect("aj-prueba", pruebas, function (p) {
        return p.estado === "DESVIACION" || p.estado === "ERROR";
      });
    });
  }

  function registrarResultado(evento) {
    evento.preventDefault();
    var id = $("res-prueba").value;
    if (!id) return mostrar("estado-resultado", "No hay pruebas para registrar.");
    mostrar("estado-resultado", "Guardando resultado…");
    enviarJson("/api/pruebas/" + id + "/resultado", "PUT", {
      resultado_obtenido: $("res-obtenido").value,
      estado: $("res-estado").value,
      observacion: $("res-observacion").value
    }).then(function () {
      mostrar("estado-resultado", "Resultado guardado.");
      return cargar();
    }).catch(function (err) {
      mostrar("estado-resultado", err.message);
    });
  }

  function registrarAjuste(evento) {
    evento.preventDefault();
    var id = $("aj-prueba").value;
    if (!id) return mostrar("estado-ajuste", "No hay desviaciones ni errores para ajustar.");
    mostrar("estado-ajuste", "Guardando ajuste…");
    enviarJson("/api/pruebas/" + id + "/ajuste", "PUT", { ajuste: $("aj-ajuste").value }).then(function () {
      mostrar("estado-ajuste", "Ajuste guardado.");
      $("aj-ajuste").value = "";
      return cargar();
    }).catch(function (err) {
      mostrar("estado-ajuste", err.message);
    });
  }

  function ejecutarAutomaticas() {
    var boton = $("btn-automaticas");
    boton.disabled = true;
    mostrar("estado-automaticas", "Ejecutando pruebas automáticas…");
    enviarJson("/api/pruebas/automaticas", "POST").then(function () {
      mostrar("estado-automaticas", "Pruebas automáticas ejecutadas. Revise la tabla para ver el detalle.");
      return cargar();
    }).catch(function (err) {
      mostrar("estado-automaticas", err.message);
    }).then(function () {
      boton.disabled = false;
    });
  }

  function iniciar() {
    $("form-resultado").addEventListener("submit", registrarResultado);
    $("form-ajuste").addEventListener("submit", registrarAjuste);
    $("btn-automaticas").addEventListener("click", ejecutarAutomaticas);
    cargar().catch(function (err) {
      mostrar("estado-resultado", "No se pudieron cargar las pruebas: " + err.message);
    });
  }

  iniciar();
})();
