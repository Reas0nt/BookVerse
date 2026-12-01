(function () {
  "use strict";

  var TIPOS = { TEMPERATURA: "Temperatura", HUMEDAD: "Humedad", CONTEO_PERSONAS: "Conteo de personas" };
  var UNIDADES = { TEMPERATURA: "°C", HUMEDAD: "%", CONTEO_PERSONAS: "personas" };

  function $(id) { return document.getElementById(id); }

  function normalizarFecha(valor) {
    // datetime-local puede entregar "YYYY-MM-DDTHH:MM"; la API espera "YYYY-MM-DDTHH:MM:SS".
    if (!valor) return "";
    return valor.length === 16 ? valor + ":00" : valor;
  }

  function celda(fila, texto, clase) {
    var td = document.createElement("td");
    td.textContent = texto;
    if (clase) td.className = clase;
    fila.appendChild(td);
    return td;
  }

  function limpiar(tbody) {
    while (tbody.firstChild) tbody.removeChild(tbody.firstChild);
  }

  function mensajeError(resp) {
    return resp.json().then(function (body) { return body.error || ("Error " + resp.status); },
      function () { return "Error " + resp.status; });
  }

  function filtros() {
    var params = new URLSearchParams();
    var sucursal = $("f-sucursal").value;
    var tipo = $("f-tipo").value;
    var desde = normalizarFecha($("f-desde").value);
    var hasta = normalizarFecha($("f-hasta").value);
    if (sucursal) params.set("sucursal_id", sucursal);
    if (tipo) params.set("tipo", tipo);
    if (desde) params.set("desde", desde);
    if (hasta) params.set("hasta", hasta);
    return params.toString();
  }

  function fetchJson(url) {
    return fetch(url).then(function (resp) {
      if (!resp.ok) return mensajeError(resp).then(function (m) { throw new Error(m); });
      return resp.json();
    });
  }

  function cargarSucursales() {
    return fetchJson("/api/sucursales").then(function (lista) {
      var select = $("f-sucursal");
      lista.forEach(function (s) {
        var opt = document.createElement("option");
        opt.value = s.id;
        opt.textContent = s.nombre;
        select.appendChild(opt);
      });
    });
  }

  function cargarSensoresForm() {
    return fetchJson("/api/sensores").then(function (lista) {
      var select = $("r-sensor");
      lista.forEach(function (s) {
        var opt = document.createElement("option");
        opt.value = s.id;
        opt.textContent = s.id + " (" + (TIPOS[s.tipo] || s.tipo) + ", " + s.ubicacion + ")";
        select.appendChild(opt);
      });
    });
  }

  function renderResumen(filas) {
    var tbody = $("tabla-resumen").querySelector("tbody");
    limpiar(tbody);
    if (filas.length === 0) {
      var vacia = document.createElement("tr");
      celda(vacia, "Sin datos para los filtros seleccionados.");
      vacia.firstChild.colSpan = 6;
      tbody.appendChild(vacia);
      return;
    }
    filas.forEach(function (f) {
      var tr = document.createElement("tr");
      celda(tr, TIPOS[f.tipo] || f.tipo);
      celda(tr, String(f.cantidad));
      celda(tr, f.promedio + " " + UNIDADES[f.tipo]);
      celda(tr, f.minimo + " " + UNIDADES[f.tipo]);
      celda(tr, f.maximo + " " + UNIDADES[f.tipo]);
      celda(tr, String(f.fuera_de_rango));
      tbody.appendChild(tr);
    });
  }

  function renderLecturas(filas) {
    var tbody = $("tabla-lecturas").querySelector("tbody");
    limpiar(tbody);
    if (filas.length === 0) {
      var vacia = document.createElement("tr");
      celda(vacia, "Sin lecturas para los filtros seleccionados.");
      vacia.firstChild.colSpan = 6;
      tbody.appendChild(vacia);
      return;
    }
    filas.forEach(function (l) {
      var tr = document.createElement("tr");
      if (l.fuera_de_rango) tr.className = "fuera-rango";
      celda(tr, l.fecha_hora.replace("T", " "));
      celda(tr, l.sucursal);
      celda(tr, l.sensor_id);
      celda(tr, TIPOS[l.tipo] || l.tipo);
      celda(tr, l.valor + " " + UNIDADES[l.tipo]);
      celda(tr, l.fuera_de_rango ? "Fuera de rango" : "Normal");
      tbody.appendChild(tr);
    });
  }

  function renderAlertas(lista) {
    var ul = $("lista-alertas");
    limpiar(ul);
    if (lista.length === 0) {
      var li = document.createElement("li");
      li.textContent = "No hay alertas registradas.";
      ul.appendChild(li);
      return;
    }
    lista.forEach(function (a) {
      var li = document.createElement("li");
      li.textContent = a.fecha_hora.replace("T", " ") + " · " + a.tipo + " · " + a.mensaje;
      ul.appendChild(li);
    });
  }

  function setEstado(id, texto) {
    $(id).textContent = texto;
  }

  function cargarDatos() {
    var qs = filtros();
    var sufijo = qs ? "?" + qs : "";
    setEstado("estado", "Cargando...");
    return Promise.all([
      fetchJson("/api/historico/resumen" + sufijo),
      fetchJson("/api/lecturas" + sufijo),
      fetchJson("/api/alertas" + sufijo.replace(/tipo=[^&]*&?/, "")),
    ]).then(function (res) {
      renderResumen(res[0]);
      renderLecturas(res[1]);
      renderAlertas(res[2]);
      setEstado("estado", "Datos actualizados: " + res[1].length + " lecturas.");
    }).catch(function (err) {
      setEstado("estado", "No se pudieron cargar los datos: " + err.message);
    });
  }

  function registrarLectura(evento) {
    evento.preventDefault();
    var payload = {
      sensor_id: $("r-sensor").value,
      valor: Number($("r-valor").value),
      fecha_hora: normalizarFecha($("r-fecha").value),
    };
    fetch("/api/lecturas", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }).then(function (resp) {
      if (resp.status === 201) {
        return resp.json().then(function (body) {
          setEstado("estado-registro", "Lectura registrada (id " + body.id + ")." +
            (body.fuera_de_rango ? " Se generó una alerta: valor fuera de rango." : ""));
          return cargarDatos();
        });
      }
      return mensajeError(resp).then(function (m) {
        setEstado("estado-registro", "No se registró la lectura: " + m);
      });
    }).catch(function () {
      setEstado("estado-registro", "Error de conexión con el servidor.");
    });
  }

  function exportarCsv() {
    var filas = document.querySelectorAll("#tabla-lecturas tbody tr");
    var lineas = ["fecha_hora,sucursal,sensor,tipo,valor,estado"];
    filas.forEach(function (tr) {
      var celdas = Array.prototype.map.call(tr.querySelectorAll("td"), function (td) {
        var texto = td.textContent.replace(/"/g, '""');
        return '"' + texto + '"';
      });
      if (celdas.length === 6) lineas.push(celdas.join(","));
    });
    var blob = new Blob(["﻿" + lineas.join("\n")], { type: "text/csv;charset=utf-8" });
    var url = URL.createObjectURL(blob);
    var enlace = document.createElement("a");
    enlace.href = url;
    enlace.download = "historico_condiciones.csv";
    document.body.appendChild(enlace);
    enlace.click();
    document.body.removeChild(enlace);
    URL.revokeObjectURL(url);
  }

  function iniciar() {
    $("form-filtros").addEventListener("submit", function (e) {
      e.preventDefault();
      cargarDatos();
    });
    $("form-lectura").addEventListener("submit", registrarLectura);
    $("btn-exportar").addEventListener("click", exportarCsv);
    Promise.all([cargarSucursales(), cargarSensoresForm()])
      .then(cargarDatos)
      .catch(function (err) {
        setEstado("estado", "No se pudieron cargar los catálogos: " + err.message);
      });
  }

  document.addEventListener("DOMContentLoaded", iniciar);
})();
