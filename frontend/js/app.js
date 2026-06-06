let currentUser = null;
let notifCount = 0;
let notificaciones = [];
let charts = {};

// ===================== AUTH =====================
$(function() {
    checkAuth();
    initSocket();
    setupEventListeners();
});

function checkAuth() {
    $.get('/api/auth/me')
        .done(function(u) {
            if (u.authenticated) {
                currentUser = u;
                showApp();
                loadInitialData();
            } else {
                showLogin();
            }
        })
        .fail(function() { showLogin(); });
}

function showLogin() {
    $('#loginPage').removeClass('d-none');
    $('#appMain').addClass('d-none');
}

function showApp() {
    $('#loginPage').addClass('d-none');
    $('#appMain').removeClass('d-none');
    $('#userAvatar').text(currentUser.nombre.charAt(0).toUpperCase());
    $('#userName').text(currentUser.nombre);
    const roleMap = {'Administrador':'Administrador','Recepcionista':'Recepcionista','Jefe Area':'Jefe de \u00c1rea','Ciudadano':'Ciudadano'};
    $('#userRole').text(roleMap[currentUser.rol] || currentUser.rol);
    if (currentUser.rol === 'Administrador') {
        $('#navUsuarios, #navAuditoria').removeClass('d-none');
    }
}

function loadInitialData() {
    cargarDashboard();
    cargarTramites();
    cargarPostulantes();
}

// ===================== LOGIN =====================
$('#loginForm').on('submit', function(e) {
    e.preventDefault();
    const btn = $('#btnLogin');
    btn.prop('disabled', true).html('<span class="spinner-border spinner-border-sm me-2"></span>Ingresando...');
    $('#loginError').addClass('d-none');
    $.ajax({
        url: '/api/auth/login',
        method: 'POST',
        contentType: 'application/json',
        data: JSON.stringify({
            email: $('#loginEmail').val().trim(),
            password: $('#loginPassword').val()
        }),
        success: function(u) {
            currentUser = u;
            showApp();
            loadInitialData();
            mostrarToast('Bienvenido ' + u.nombre, 'success');
        },
        error: function(xhr) {
            const err = xhr.responseJSON ? xhr.responseJSON.error : 'Error del servidor';
            $('#loginError').removeClass('d-none').text(err);
        },
        complete: function() {
            btn.prop('disabled', false).html('<i class="bi bi-box-arrow-in-right me-2"></i>Ingresar');
        }
    });
});

$('#togglePassword').on('click', function() {
    const inp = $('#loginPassword');
    const icon = $(this).find('i');
    if (inp.attr('type') === 'password') {
        inp.attr('type', 'text');
        icon.removeClass('bi-eye').addClass('bi-eye-slash');
    } else {
        inp.attr('type', 'password');
        icon.removeClass('bi-eye-slash').addClass('bi-eye');
    }
});

$('#logoutBtn').on('click', function(e) {
    e.preventDefault();
    $.ajax({
        url: '/api/auth/logout',
        method: 'POST',
        success: function() {
            currentUser = null;
            showLogin();
            Object.values(charts).forEach(function(c) { if (c) c.destroy(); });
            charts = {};
        }
    });
});

// ===================== SOCKET.IO =====================
const socket = io();

function initSocket() {
    socket.on('connect', function() {
        console.log('Socket.IO conectado');
    });
    socket.on('notificacion', function(data) {
        notificaciones.unshift(data);
        notifCount++;
        actualizarBadge();
        renderNotificaciones();
        mostrarToast(data.mensaje, 'info');
    });
}

// ===================== NAVEGACION =====================
$(document).on('click', '.nav-link[data-section]', function(e) {
    e.preventDefault();
    const section = $(this).data('section');
    $('.nav-link[data-section]').removeClass('active');
    $(this).addClass('active');
    $('.section').removeClass('active');
    $('#section-' + section).addClass('active');
    $('#sectionTitle').text($(this).clone().children().remove().end().text().trim());
    if (section === 'dashboard') cargarDashboard();
    if (section === 'tramites') cargarTramites();
    if (section === 'reclutamiento') cargarPostulantes();
    if (section === 'usuarios' && currentUser.rol === 'Administrador') cargarUsuarios();
    if (section === 'auditoria' && currentUser.rol === 'Administrador') cargarAuditoria();
    if (window.innerWidth <= 991) {
        $('#sidebar').removeClass('open');
        $('#sidebarOverlay').removeClass('active');
    }
});

$('#menuToggle').on('click', function() {
    $('#sidebar').toggleClass('open');
    $('#sidebarOverlay').toggleClass('active');
});
$('#sidebarOverlay').on('click', function() {
    $('#sidebar').removeClass('open');
    $('#sidebarOverlay').removeClass('active');
});
$('#sidebarClose').on('click', function() {
    $('#sidebar').removeClass('open');
    $('#sidebarOverlay').removeClass('active');
});

// ===================== TOASTS =====================
function mostrarToast(mensaje, tipo) {
    tipo = tipo || 'info';
    const iconos = {success:'bi-check-circle-fill',error:'bi-x-circle-fill',info:'bi-info-circle-fill',warning:'bi-exclamation-circle-fill'};
    const bg = {success:'bg-success',error:'bg-danger',info:'bg-info',warning:'bg-warning text-dark'};
    const toast = $(
        '<div class="toast align-items-center text-white border-0 ' + (bg[tipo] || 'bg-info') + ' mb-2" role="alert">' +
        '<div class="d-flex"><div class="toast-body"><i class="bi ' + (iconos[tipo] || 'bi-info-circle-fill') + ' me-2"></i>' + mensaje + '</div>' +
        '<button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button></div></div>'
    );
    $('#toastContainer').append(toast);
    const bsToast = new bootstrap.Toast(toast[0], {delay: 4000});
    bsToast.show();
    toast.on('hidden.bs.toast', function() { $(this).remove(); });
}

// ===================== NOTIFICACIONES =====================
$('#markNotifRead').on('click', function() {
    $.ajax({url:'/api/notificaciones/leer',method:'PUT'});
});

function actualizarBadge() {
    const badge = $('#notifBadge');
    if (notifCount > 0) {
        badge.text(notifCount).removeClass('d-none');
    } else {
        badge.addClass('d-none');
    }
}

function renderNotificaciones() {
    const container = $('#notifList');
    container.empty();
    if (notificaciones.length === 0) {
        container.html('<small class="text-muted px-3">No hay notificaciones nuevas.</small>');
        return;
    }
    notificaciones.slice(0, 20).forEach(function(n) {
        const fecha = n.timestamp ? new Date(n.timestamp).toLocaleString('es-PE') : '';
        container.append(
            '<div class="notif-item">' +
            '<div class="notif-tramite-id">Tr\u00e1mite #' + n.tramite_id + ' - ' + n.estado + '</div>' +
            '<div class="notif-mensaje">' + n.mensaje + '</div>' +
            '<div class="notif-fecha">' + fecha + '</div></div>'
        );
    });
}

// ===================== DASHBOARD =====================
function cargarDashboard() {
    $.get('/api/analytics', function(data) {
        $('#statTotal').text(data.total || 0);
        $('#statPendientes').text(data.pendientes || 0);
        $('#statResueltos').text(data.resueltos || 0);
        $('#statCriticos').text(data.criticos || 0);
        $('#statTiempoPromedio').text('Tiempo promedio: ' + (data.tiempo_promedio || 0) + 'h');
        renderCharts(data);
    });
    $.get('/api/tramites', function(data) {
        const tbody = $('#tablaRecientes tbody').empty();
        data.slice(0, 5).forEach(function(t) { tbody.append(renderFilaTramite(t)); });
    });
}

function renderCharts(data) {
    // Chart por Area
    if (charts.areas) charts.areas.destroy();
    const ctxAreas = document.getElementById('chartAreas');
    if (ctxAreas) {
        const entries = Object.entries(data.por_area || {}).sort(function(a,b) { return b[1]-a[1]; });
        charts.areas = new Chart(ctxAreas, {
            type: 'bar',
            data: {
                labels: entries.map(function(e) { return e[0]; }),
                datasets: [{
                    label: 'Tr\u00e1mites',
                    data: entries.map(function(e) { return e[1]; }),
                    backgroundColor: ['#2d5a8e','#f0b429','#059669','#dc2626','#7c3aed','#0d9488','#db2777','#2563eb','#d97706'],
                    borderRadius: 4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: { y: { beginAtZero: true, ticks: { stepSize: 1 } } }
            }
        });
    }

    // Chart por Prioridad
    if (charts.prioridad) charts.prioridad.destroy();
    const ctxPrio = document.getElementById('chartPrioridad');
    if (ctxPrio) {
        const p = data.por_prioridad || {};
        charts.prioridad = new Chart(ctxPrio, {
            type: 'doughnut',
            data: {
                labels: Object.keys(p),
                datasets: [{
                    data: Object.values(p),
                    backgroundColor: ['#dc2626','#f0b429','#059669'],
                    borderWidth: 0
                }]
            },
            options: { responsive: true, plugins: { legend: { position: 'bottom' } } }
        });
    }

    // Chart por Estado
    if (charts.estado) charts.estado.destroy();
    const ctxEst = document.getElementById('chartEstado');
    if (ctxEst) {
        const e = data.por_estado || {};
        charts.estado = new Chart(ctxEst, {
            type: 'doughnut',
            data: {
                labels: Object.keys(e),
                datasets: [{
                    data: Object.values(e),
                    backgroundColor: ['#2563eb','#f0b429','#7c3aed','#dc2626','#059669','#94a3b8'],
                    borderWidth: 0
                }]
            },
            options: { responsive: true, plugins: { legend: { position: 'bottom' } } }
        });
    }

    // Chart por Mes
    if (charts.mes) charts.mes.destroy();
    const ctxMes = document.getElementById('chartMes');
    if (ctxMes) {
        const m = data.por_mes || {};
        const labels = Object.keys(m).sort();
        const valores = labels.map(function(l) { return m[l]; });
        charts.mes = new Chart(ctxMes, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Tr\u00e1mites',
                    data: valores,
                    borderColor: '#2d5a8e',
                    backgroundColor: 'rgba(45,90,142,0.1)',
                    fill: true,
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                plugins: { legend: { display: false } },
                scales: { y: { beginAtZero: true, ticks: { stepSize: 1 } } }
            }
        });
    }
}

// ===================== TRAMITES =====================
function renderFilaTramite(t, conAccion) {
    const tr = $('<tr>');
    const idLink = $('<a href="#" class="ver-detalle text-decoration-none fw-semibold" data-id="' + t.id + '">').text(t.id);
    tr.append($('<td class="ps-3">').append(idLink));
    tr.append($('<td>').text(t.solicitante || 'An\u00f3nimo'));
    tr.append($('<td>').text((t.texto || '').substring(0, 40) + ((t.texto || '').length > 40 ? '...' : '')));
    tr.append($('<td>').text(t.area || '-'));
    tr.append($('<td>').append(renderPrioridadBadge(t.prioridad)));
    tr.append($('<td>').append(renderEstadoBadge(t.estado)));
    if (conAccion !== false) {
        const btn = $('<button class="btn btn-sm btn-outline-primary ver-detalle" data-id="' + t.id + '"><i class="bi bi-eye"></i></button>');
        tr.append($('<td class="pe-3">').append(btn));
    }
    return tr;
}

function renderPrioridadBadge(p) {
    const cls = p === 'Alta' ? 'badge-prioridad-alta' : p === 'Media' ? 'badge-prioridad-media' : 'badge-prioridad-baja';
    return $('<span class="badge ' + cls + '">').text(p);
}

function renderEstadoBadge(e) {
    const map = {
        'Recibido':'badge-estado-recibido','En Proceso':'badge-estado-proceso','Derivado':'badge-estado-derivado',
        'Observado':'badge-estado-observado','Completado':'badge-estado-completado','Archivado':'badge-estado-archivado'
    };
    return $('<span class="badge ' + (map[e] || '') + '">').text(e);
}

function renderEstadoPostulanteBadge(e) {
    const map = {
        'Apto':'badge-estado-apto','En evaluacion':'badge-estado-evaluacion','No apto':'badge-estado-noapto',
        'Preseleccionado':'badge-estado-preseleccionado','Entrevistado':'badge-estado-entrevistado',
        'Contratado':'badge-estado-contratado','Descartado':'badge-estado-descartado'
    };
    return $('<span class="badge ' + (map[e] || '') + '">').text(e);
}

function renderDetalleTramite(t, container) {
    const div = $(container).empty();
    div.append(
        '<div class="mb-3">' +
        '<h6 class="fw-bold"><i class="bi bi-file-text me-2 text-primary"></i>Tr\u00e1mite #' + t.id + '</h6>' +
        '<p class="text-muted mb-2">' + (t.texto || '') + '</p>' +
        '<div class="d-flex flex-wrap gap-2 mb-2">' +
        renderPrioridadBadge(t.prioridad)[0].outerHTML + ' ' +
        renderEstadoBadge(t.estado)[0].outerHTML +
        '<span class="badge bg-light text-dark"><i class="bi bi-building me-1"></i>' + (t.area || '') + '</span>' +
        (t.confianza ? '<span class="badge bg-info"><i class="bi bi-bar-chart me-1"></i>Confianza: ' + t.confianza + '%</span>' : '') +
        '</div>' +
        '<div class="small text-muted bg-light p-2 rounded"><i class="bi bi-person me-1"></i>' + (t.solicitante || '') +
        (t.dni ? ' | DNI: ' + t.dni : '') + (t.direccion ? ' | ' + t.direccion : '') + '</div>' +
        '</div>'
    );

    // Timeline
    if (t.historial && t.historial.length > 0) {
        div.append('<h6 class="fw-semibold mt-3"><i class="bi bi-clock-history me-2 text-primary"></i>Historial</h6><div class="timeline">');
        t.historial.forEach(function(h) {
            div.append(
                '<div class="timeline-item">' +
                '<div class="fecha">' + new Date(h.fecha).toLocaleString('es-PE') + '</div>' +
                '<div class="estado">' + h.estado + '</div>' +
                '<div class="nota">' + (h.nota || '') + '</div>' +
                (h.usuario_nombre ? '<div class="small text-muted">Por: ' + h.usuario_nombre + '</div>' : '') +
                '</div>'
            );
        });
        div.append('</div>');
    }

    // Form cambio estado (solo no ciudadano)
    if (currentUser && currentUser.rol !== 'Ciudadano') {
        const estados = ['Recibido','En Proceso','Derivado','Observado','Completado','Archivado'];
        div.append(
            '<hr><h6 class="fw-semibold"><i class="bi bi-arrow-repeat me-2 text-primary"></i>Actualizar Estado</h6>' +
            '<div class="row g-2">' +
            '<div class="col-md-4"><select class="form-select form-select-sm" id="selEstado">' +
            estados.map(function(e) { return '<option value="' + e + '"' + (e === t.estado ? ' selected' : '') + '>' + e + '</option>'; }).join('') +
            '</select></div>' +
            '<div class="col-md-5"><input type="text" class="form-control form-control-sm" id="txtNotaEstado" placeholder="Nota opcional..."></div>' +
            '<div class="col-md-3"><button class="btn btn-primary btn-sm w-100" id="btnActualizarEstado"><i class="bi bi-check me-1"></i>Actualizar</button></div>' +
            '</div>'
        );
        $('#btnActualizarEstado').off('click').on('click', function() {
            actualizarEstado(t.id, $('#selEstado').val(), $('#txtNotaEstado').val(), container);
        });
    }
}

function actualizarEstado(id, estado, nota, container) {
    $.ajax({
        url: '/api/tramites/' + id + '/estado',
        method: 'PUT',
        contentType: 'application/json',
        data: JSON.stringify({ estado: estado, nota: nota }),
        success: function() {
            mostrarToast('Estado actualizado a: ' + estado, 'success');
            cargarDashboard();
            cargarTramites();
            $.get('/api/tramites/' + id, function(t) { renderDetalleTramite(t, container); });
        },
        error: function(xhr) {
            mostrarToast(xhr.responseJSON ? xhr.responseJSON.error : 'Error', 'error');
        }
    });
}

// ===================== EVENTOS TRAMITES =====================
$(document).on('click', '.ver-detalle', function(e) {
    e.preventDefault();
    const id = $(this).data('id');
    $.get('/api/tramites/' + id, function(t) {
        renderDetalleTramite(t, $('#detalleBody'));
        var modal = new bootstrap.Modal(document.getElementById('modalDetalle'));
        modal.show();
    }).fail(function() { mostrarToast('Error al obtener detalle', 'error'); });
});

$('#formTramite').on('submit', function(e) {
    e.preventDefault();
    const data = {
        texto: $('#txtTramite').val().trim(),
        solicitante: $('#txtSolicitante').val().trim(),
        dni: $('#txtDni').val().trim(),
        direccion: $('#txtDireccion').val().trim()
    };
    if (!data.texto) { mostrarToast('La descripci\u00f3n del tr\u00e1mite es obligatoria.', 'warning'); return; }
    const btn = $('#btnRegistrar');
    btn.prop('disabled', true).html('<span class="spinner-border spinner-border-sm me-1"></span> Registrando...');
    $.ajax({
        url: '/api/tramites',
        method: 'POST',
        contentType: 'application/json',
        data: JSON.stringify(data),
        success: function(t) {
            mostrarToast('Tr\u00e1mite #' + t.id + ' registrado. Asignado a: ' + t.area, 'success');
            $('#formTramite')[0].reset();
            $('#resultadoIA').addClass('d-none');
            cargarDashboard();
            cargarTramites();
        },
        error: function(xhr) { mostrarToast(xhr.responseJSON ? xhr.responseJSON.error : 'Error', 'error'); },
        complete: function() { btn.prop('disabled', false).html('<i class="bi bi-save me-1"></i> Registrar Tr\u00e1mite'); }
    });
});

$('#btnPredecir').on('click', function() {
    const texto = $('#txtTramite').val().trim();
    if (!texto) { mostrarToast('Describe el tr\u00e1mite primero.', 'warning'); return; }
    const btn = $(this);
    btn.prop('disabled', true).html('<span class="spinner-border spinner-border-sm me-1"></span> Analizando...');
    $.ajax({
        url: '/api/predict',
        method: 'POST',
        contentType: 'application/json',
        data: JSON.stringify({ texto: texto }),
        success: function(r) {
            $('#iaArea').text(r.area);
            const badge = $('#iaPrioridadBadge');
            badge.removeClass('bg-warning bg-danger bg-success');
            if (r.prioridad === 'Alta') badge.addClass('bg-danger');
            else if (r.prioridad === 'Media') badge.addClass('bg-warning');
            else badge.addClass('bg-success');
            badge.text('Prioridad: ' + r.prioridad);
            $('#iaConfianza').text(r.confianza_area + '% \u00e1rea, ' + r.confianza_prioridad + '% prioridad');
            $('#resultadoIA').removeClass('d-none');
        },
        error: function(xhr) { mostrarToast(xhr.responseJSON ? xhr.responseJSON.error : 'Error', 'error'); },
        complete: function() { btn.prop('disabled', false).html('<i class="bi bi-robot me-1"></i> Analizar con IA'); }
    });
});

$('#btnBuscarTramite').on('click', function() {
    const id = $('#txtBuscarTramite').val().trim();
    if (!id) { mostrarToast('Ingresa un c\u00f3digo de tr\u00e1mite.', 'warning'); return; }
    $('#resultadoSeguimiento').html('<div class="text-center py-4"><div class="spinner-border text-primary"></div></div>');
    $.get('/api/tramites/' + id, function(t) {
        renderDetalleTramite(t, $('#resultadoSeguimiento'));
    }).fail(function() {
        $('#resultadoSeguimiento').html('<div class="alert alert-danger">Tr\u00e1mite no encontrado.</div>');
    });
});

$('#txtBuscarTramite').on('keypress', function(e) {
    if (e.which === 13) $('#btnBuscarTramite').click();
});

function cargarTramites(filtro) {
    const url = filtro ? '/api/tramites?filtro=' + encodeURIComponent(filtro) : '/api/tramites';
    $.get(url, function(data) {
        const tbody = $('#tablaTodos tbody').empty();
        data.forEach(function(t) { tbody.append(renderFilaTramite(t, true)); });
    });
}

$('#btnFiltrar').on('click', function() {
    cargarTramites($('#txtFiltroTramites').val().trim());
});
$('#txtFiltroTramites').on('keypress', function(e) {
    if (e.which === 13) $('#btnFiltrar').click();
});

// ===================== RECLUTAMIENTO =====================
function cargarPostulantes() {
    $.get('/api/reclutamiento/postulantes', function(data) {
        const tbody = $('#tablaPostulantes tbody').empty();
        if (data.length === 0) {
            tbody.append('<tr><td colspan="7" class="text-center text-muted py-4">No hay postulantes registrados</td></tr>');
            return;
        }
        data.forEach(function(p) {
            const tr = $('<tr>');
            tr.append($('<td class="ps-3">').text(p.id));
            tr.append($('<td>').text(p.nombre));
            tr.append($('<td>').text(p.puesto_postula));
            tr.append($('<td>').append(renderEstadoPostulanteBadge(p.estado)));
            tr.append($('<td class="fw-bold">').text((p.puntaje_total || 0) + '%'));
            tr.append($('<td>').text((p.confianza || 0).toFixed(1) + '%'));
            const ac = $('<td class="pe-3">');
            ac.append('<button class="btn btn-sm btn-outline-primary me-1 ver-postulante" data-id="' + p.id + '"><i class="bi bi-eye"></i></button>');
            if (currentUser && currentUser.rol !== 'Ciudadano') {
                ac.append('<button class="btn btn-sm btn-outline-warning cambiar-estado-postulante" data-id="' + p.id + '" data-estado="' + p.estado + '"><i class="bi bi-arrow-repeat"></i></button>');
            }
            tr.append(ac);
            tbody.append(tr);
        });
    });
}

$(document).on('click', '.ver-postulante', function() {
    const id = $(this).data('id');
    $.get('/api/reclutamiento/postulantes/' + id, function(p) {
        const div = $('#postulanteBody').empty();
        const color = p.puntaje_total >= 70 ? '#059669' : p.puntaje_total >= 40 ? '#d97706' : '#dc2626';
        div.append(
            '<div class="text-center mb-3">' +
            '<div class="score-circle" style="background:' + color + ';">' + (p.puntaje_total || 0) + '%</div>' +
            '<h6 class="fw-bold mt-2">' + p.nombre + '</h6>' +
            '<span class="badge bg-light text-dark me-1"><i class="bi bi-briefcase"></i> ' + p.puesto_postula + '</span> ' +
            renderEstadoPostulanteBadge(p.estado)[0].outerHTML +
            '</div>' +
            '<div class="row g-2 small mb-3">' +
            (p.email ? '<div class="col-6"><strong>Email:</strong> ' + p.email + '</div>' : '') +
            (p.telefono ? '<div class="col-6"><strong>Tel\u00e9fono:</strong> ' + p.telefono + '</div>' : '') +
            (p.dni ? '<div class="col-6"><strong>DNI:</strong> ' + p.dni + '</div>' : '') +
            '<div class="col-6"><strong>Confianza:</strong> ' + (p.confianza || 0).toFixed(1) + '%</div>' +
            '</div>'
        );
        if (p.estudios) { div.append('<div class="mb-2"><strong>Estudios:</strong><br>' + p.estudios + '</div>'); }
        if (p.habilidades) {
            const h = typeof p.habilidades === 'string' ? JSON.parse(p.habilidades) : p.habilidades;
            if (Array.isArray(h) && h.length > 0) {
                div.append('<div class="mb-2"><strong>Habilidades:</strong><br>' +
                    h.map(function(s) { return '<span class="badge bg-light text-dark me-1">' + s + '</span>'; }).join('') + '</div>');
            }
        }
        if (p.resultados_ml && p.resultados_ml.length > 0) {
            div.append(
                '<hr><h6 class="fw-semibold"><i class="bi bi-robot me-2 text-primary"></i>Resultados ML</h6>' +
                '<div class="table-responsive"><table class="table table-sm small">' +
                '<thead><tr><th>Tipo</th><th>Predicci\u00f3n</th><th>Confianza</th><th>Fecha</th></tr></thead><tbody>' +
                p.resultados_ml.map(function(r) {
                    return '<tr><td>' + r.tipo_prediccion + '</td><td>' + r.etiqueta_predicha + '</td><td>' + (r.confianza || 0).toFixed(1) + '%</td><td>' + new Date(r.fecha_prediccion).toLocaleDateString() + '</td></tr>';
                }).join('') +
                '</tbody></table></div>'
            );
        }
        if (p.contenido_texto) {
            div.append('<hr><button class="btn btn-sm btn-outline-secondary" onclick="$(\'#cvTextoCompleto\').toggleClass(\'d-none\')">Ver texto completo del CV</button>' +
                '<div id="cvTextoCompleto" class="d-none small text-muted mt-2 p-2 bg-light rounded" style="max-height:200px;overflow-y:auto">' + p.contenido_texto.substring(0, 2000) + '</div>');
        }
        var modal = new bootstrap.Modal(document.getElementById('modalPostulante'));
        modal.show();
    });
});

$(document).on('click', '.cambiar-estado-postulante', function() {
    const id = $(this).data('id');
    const estado = $(this).data('estado');
    $('#editPostulanteId').val(id);
    $('#selEstadoPostulante').val(estado);
    var modal = new bootstrap.Modal(document.getElementById('modalCambioEstado'));
    modal.show();
});

$('#btnGuardarEstadoPostulante').on('click', function() {
    const id = $('#editPostulanteId').val();
    const estado = $('#selEstadoPostulante').val();
    $.ajax({
        url: '/api/reclutamiento/postulantes/' + id + '/estado',
        method: 'PUT',
        contentType: 'application/json',
        data: JSON.stringify({ estado: estado }),
        success: function() {
            mostrarToast('Estado actualizado a: ' + estado, 'success');
            cargarPostulantes();
            bootstrap.Modal.getInstance(document.getElementById('modalCambioEstado')).hide();
        },
        error: function(xhr) { mostrarToast(xhr.responseJSON ? xhr.responseJSON.error : 'Error', 'error'); }
    });
});

$('#btnAnalizarCurriculum').on('click', function() {
    const perfil = $('#txtPerfil').val().trim();
    const curriculum = $('#txtCurriculum').val().trim();
    const file = $('#cvFile')[0].files[0];
    const nombre = $('#cvNombre').val().trim();
    const puesto = $('#cvPuesto').val().trim();
    if (!perfil) { mostrarToast('El perfil requerido es obligatorio.', 'warning'); return; }
    if (!nombre || !puesto) { mostrarToast('Nombre y puesto son obligatorios.', 'warning'); return; }

    if (file) {
        const formData = new FormData();
        formData.append('file', file);
        formData.append('perfil', perfil);
        formData.append('nombre', nombre);
        formData.append('email', $('#cvEmail').val().trim());
        formData.append('telefono', $('#cvTelefono').val().trim());
        formData.append('dni', $('#cvDni').val().trim());
        formData.append('puesto', puesto);
        if (curriculum) formData.append('curriculum_texto', curriculum);

        const btn = $(this);
        btn.prop('disabled', true).html('<span class="spinner-border spinner-border-sm me-1"></span> Subiendo y analizando...');
        $.ajax({
            url: '/api/reclutamiento/upload',
            method: 'POST',
            data: formData,
            processData: false,
            contentType: false,
            success: function(r) {
                mostrarResultadoCV(r);
                cargarPostulantes();
                $('#formCurriculum')[0].reset();
            },
            error: function(xhr) { mostrarToast(xhr.responseJSON ? xhr.responseJSON.error : 'Error', 'error'); },
            complete: function() { btn.prop('disabled', false).html('<i class="bi bi-brain me-1"></i> Analizar y Guardar'); }
        });
    } else if (curriculum) {
        if (!perfil || !curriculum) { mostrarToast('Completa perfil y CV.', 'warning'); return; }
        const btn = $(this);
        btn.prop('disabled', true).html('<span class="spinner-border spinner-border-sm me-1"></span> Analizando...');
        $.ajax({
            url: '/api/reclutamiento/analizar',
            method: 'POST',
            contentType: 'application/json',
            data: JSON.stringify({
                perfil: perfil, curriculum: curriculum,
                nombre: nombre, email: $('#cvEmail').val().trim(),
                telefono: $('#cvTelefono').val().trim(), dni: $('#cvDni').val().trim(),
                puesto: puesto
            }),
            success: function(r) {
                mostrarResultadoCV(r);
                cargarPostulantes();
                $('#txtPerfil, #txtCurriculum, #cvNombre, #cvEmail, #cvTelefono, #cvDni, #cvPuesto').val('');
            },
            error: function(xhr) { mostrarToast(xhr.responseJSON ? xhr.responseJSON.error : 'Error', 'error'); },
            complete: function() { btn.prop('disabled', false).html('<i class="bi bi-brain me-1"></i> Analizar y Guardar'); }
        });
    } else {
        mostrarToast('Adjunta un PDF o pega el texto del CV.', 'warning');
    }

    function mostrarResultadoCV(r) {
        const color = r.puntaje_total >= 70 ? '#059669' : r.puntaje_total >= 40 ? '#d97706' : '#dc2626';
        const recClass = r.nivel === 'alto' ? 'bg-success text-white' : r.nivel === 'medio' ? 'bg-warning text-dark' : 'bg-danger text-white';
        const recIcon = r.nivel === 'alto' ? 'bi-check-circle-fill' : r.nivel === 'medio' ? 'bi-exclamation-circle-fill' : 'bi-x-circle-fill';
        const container = $('#resultadoCurriculum').removeClass('d-none').empty();
        container.append(
            '<div class="card border mt-3">' +
            '<div class="card-body text-center">' +
            '<div class="score-circle" style="background:' + color + ';">' + (r.puntaje_total || 0) + '%</div>' +
            '<p class="fw-semibold mt-2">Compatibilidad con el perfil</p>' +
            '<div class="row g-2 small">' +
            '<div class="col-6"><div class="p-2 bg-light rounded"><div class="fw-bold" style="color:' + color + ';">' + r.puntaje_total + '%</div><small class="text-muted">General</small></div></div>' +
            '<div class="col-6"><div class="p-2 bg-light rounded"><div class="fw-bold text-primary">' + r.puntaje_experiencia + '%</div><small class="text-muted">Experiencia</small></div></div>' +
            '<div class="col-6"><div class="p-2 bg-light rounded"><div class="fw-bold text-purple" style="color:#7c3aed">' + r.puntaje_formacion + '%</div><small class="text-muted">Formaci\u00f3n</small></div></div>' +
            '<div class="col-6"><div class="p-2 bg-light rounded"><div class="fw-bold text-teal" style="color:#0d9488">' + r.similitud_textual + '%</div><small class="text-muted">Similitud</small></div></div>' +
            '</div>' +
            '<div class="mt-3 p-2 rounded ' + recClass + '"><i class="bi ' + recIcon + ' me-1"></i><strong>' + r.recomendacion + '</strong> (Confianza: ' + (r.confianza || 0).toFixed(1) + '%)</div>' +
            (r.postulante_id ? '<div class="mt-2 text-muted small">Registrado como postulante #' + r.postulante_id + '</div>' : '') +
            '</div></div>'
        );
        mostrarToast('An\u00e1lisis completado: ' + r.recomendacion, 'success');
    }
});

// ===================== REPORTES =====================
$('#btnExportPDFTramites').on('click', function() {
    const filtro = $('#txtFiltroTramites').val().trim();
    window.open('/api/reportes/tramites/pdf' + (filtro ? '?filtro=' + encodeURIComponent(filtro) : ''), '_blank');
});
$('#btnExportExcelTramites').on('click', function() {
    const filtro = $('#txtFiltroTramites').val().trim();
    window.open('/api/reportes/tramites/excel' + (filtro ? '?filtro=' + encodeURIComponent(filtro) : ''), '_blank');
});
$('#btnReporteTramitesPDF').on('click', function() { window.open('/api/reportes/tramites/pdf', '_blank'); });
$('#btnReporteTramitesExcel').on('click', function() { window.open('/api/reportes/tramites/excel', '_blank'); });
$('#btnReportePostulantesPDF').on('click', function() { window.open('/api/reportes/postulantes/pdf', '_blank'); });
$('#btnReportePostulantesExcel').on('click', function() { window.open('/api/reportes/postulantes/excel', '_blank'); });
$('#btnExportPDFPostulantes').on('click', function() { window.open('/api/reportes/postulantes/pdf', '_blank'); });
$('#btnExportExcelPostulantes').on('click', function() { window.open('/api/reportes/postulantes/excel', '_blank'); });

// ===================== USUARIOS (ADMIN) =====================
function cargarUsuarios() {
    $.get('/api/usuarios', function(data) {
        const tbody = $('#tablaUsuarios tbody').empty();
        data.forEach(function(u) {
            const tr = $('<tr>');
            tr.append($('<td class="ps-3">').text(u.id));
            tr.append($('<td>').text(u.nombre));
            tr.append($('<td>').text(u.email));
            tr.append($('<td>').append('<span class="badge bg-primary">' + u.rol + '</span>'));
            tr.append($('<td>').text(u.dni || '-'));
            tr.append($('<td>').append(u.activo ? '<span class="badge bg-success">Activo</span>' : '<span class="badge bg-secondary">Inactivo</span>'));
            tr.append($('<td class="pe-3">').append(
                '<button class="btn btn-sm btn-outline-primary editar-usuario" data-id="' + u.id + '"><i class="bi bi-pencil"></i></button>'
            ));
            tbody.append(tr);
        });
    });
}

$(document).on('click', '.editar-usuario', function() {
    const id = $(this).data('id');
    $.get('/api/usuarios', function(users) {
        const u = users.find(function(x) { return x.id === id; });
        if (!u) return;
        $('#modalUsuarioTitle').html('<i class="bi bi-person me-2 text-primary"></i>Editar Usuario');
        $('#editUserId').val(u.id);
        $('#usrNombre').val(u.nombre);
        $('#usrEmail').val(u.email);
        $('#usrRol').val(u.rol);
        $('#usrDni').val(u.dni || '');
        $('#usrPassword').val('');
        $('#usrActivo').prop('checked', !!u.activo);
        new bootstrap.Modal(document.getElementById('modalUsuario')).show();
    });
});

$('#btnNuevoUsuario').on('click', function() {
    $('#modalUsuarioTitle').html('<i class="bi bi-person-plus me-2 text-primary"></i>Nuevo Usuario');
    $('#editUserId').val('');
    $('#formUsuario')[0].reset();
    $('#usrActivo').prop('checked', true);
    new bootstrap.Modal(document.getElementById('modalUsuario')).show();
});

$('#btnGuardarUsuario').on('click', function() {
    const id = $('#editUserId').val();
    const data = {
        nombre: $('#usrNombre').val().trim(),
        email: $('#usrEmail').val().trim(),
        rol: $('#usrRol').val(),
        dni: $('#usrDni').val().trim(),
        activo: $('#usrActivo').is(':checked') ? 1 : 0,
        password: $('#usrPassword').val()
    };
    if (!data.nombre || !data.email) { mostrarToast('Nombre y email son obligatorios.', 'warning'); return; }
    if (!id && data.password.length < 6) { mostrarToast('La contrase\u00f1a debe tener al menos 6 caracteres.', 'warning'); return; }
    const method = id ? 'PUT' : 'POST';
    const url = id ? '/api/usuarios/' + id : '/api/usuarios';
    $.ajax({
        url: url, method: method,
        contentType: 'application/json',
        data: JSON.stringify(data),
        success: function() {
            mostrarToast('Usuario guardado exitosamente.', 'success');
            bootstrap.Modal.getInstance(document.getElementById('modalUsuario')).hide();
            cargarUsuarios();
        },
        error: function(xhr) { mostrarToast(xhr.responseJSON ? xhr.responseJSON.error : 'Error', 'error'); }
    });
});

// ===================== AUDITORIA (ADMIN) =====================
function cargarAuditoria() {
    $.get('/api/auditoria', function(data) {
        const tbody = $('#tablaAuditoria tbody').empty();
        if (data.length === 0) {
            tbody.append('<tr><td colspan="7" class="text-center text-muted py-4">No hay registros de auditor\u00eda</td></tr>');
            return;
        }
        data.forEach(function(a) {
            const tr = $('<tr>');
            tr.append($('<td class="ps-3 small">').text(a.fecha ? new Date(a.fecha).toLocaleString('es-PE') : ''));
            tr.append($('<td>').text(a.usuario_nombre || '-'));

            const accCls = a.accion && a.accion.startsWith('CREAR') ? 'text-success' :
                a.accion && (a.accion.startsWith('ACTUALIZAR') || a.accion.startsWith('INICIO')) ? 'text-primary' : 'text-info';
            tr.append($('<td class="' + accCls + ' fw-semibold small">').text(a.accion || ''));
            tr.append($('<td class="small">').text(a.tabla_afectada || ''));
            tr.append($('<td class="small">').text(a.registro_id || '-'));
            tr.append($('<td class="small">').text(a.direccion_ip || '-'));
            let detalle = '';
            if (a.valor_nuevo) {
                try {
                    const v = typeof a.valor_nuevo === 'string' ? JSON.parse(a.valor_nuevo) : a.valor_nuevo;
                    detalle = Object.entries(v).map(function(e) { return e[0] + ': ' + e[1]; }).join(', ');
                } catch(e) { detalle = JSON.stringify(a.valor_nuevo); }
            }
            tr.append($('<td class="pe-3 small text-muted">').text(detalle.substring(0, 80)));
            tbody.append(tr);
        });
    });
}

// ===================== RELOJ =====================
function actualizarFecha() {
    const ahora = new Date();
    const opts = { year:'numeric', month:'long', day:'numeric', hour:'2-digit', minute:'2-digit' };
    $('#fechaActual').text(ahora.toLocaleDateString('es-PE', opts));
}
actualizarFecha();
setInterval(actualizarFecha, 60000);

// ===================== NOTIFICACIONES DROPDOWN INIT =====================
$('#notifBtn').on('click', function() {
    if (notificaciones.length === 0) {
        $('#notifList').html('<small class="text-muted px-3 py-2 d-block">No hay notificaciones nuevas.</small>');
    }
});

// ===================== ACTUALIZACION PERIODICA =====================
setInterval(function() {
    if (currentUser) {
        cargarDashboard();
    }
}, 30000);
