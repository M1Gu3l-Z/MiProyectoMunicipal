import os
import uuid
import re
import json
import io
import csv
from datetime import datetime, timedelta
from functools import wraps
from io import StringIO

import pymysql
import pymysql.cursors
from flask import (
    Flask, request, jsonify, send_from_directory,
    session, make_response
)
from flask_cors import CORS
from flask_socketio import SocketIO, emit
import joblib
import bcrypt

app = Flask(__name__)
app.config.from_pyfile('config.py')
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(os.path.dirname(BASE_DIR), 'frontend')
MODELS_DIR = os.path.join(BASE_DIR, 'models')
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')

os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

CORS(app, supports_credentials=True)
socketio = SocketIO(app, cors_allowed_origins="*")

from config import DB_CONFIG

app.config.update(
    SECRET_KEY=os.environ.get('SECRET_KEY', 'municipalidad-secret-key-2026'),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
    MAX_CONTENT_LENGTH=10 * 1024 * 1024
)

AREAS_MUNICIPALES = [
    'Comercializacion', 'Defensa Civil', 'Desarrollo Urbano', 'Fiscalizacion',
    'Medio Ambiente', 'Obras Publicas', 'Registro Civil', 'Rentas', 'Salud'
]

ESTADOS_VALIDOS = ['Recibido', 'En Proceso', 'Derivado', 'Observado', 'Completado', 'Archivado']
ROLES_VALIDOS = ['Administrador', 'Recepcionista', 'Jefe Area', 'Ciudadano']


def get_db():
    return pymysql.connect(
        host=DB_CONFIG['host'],
        port=DB_CONFIG['port'],
        user=DB_CONFIG['user'],
        password=DB_CONFIG['password'],
        database=DB_CONFIG['database'],
        charset=DB_CONFIG['charset'],
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False
    )


# ===================== AUTH DECORATORS =====================

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'No autorizado', 'code': 'AUTH_REQUIRED'}), 401
        try:
            db = get_db()
            with db.cursor() as cursor:
                cursor.execute("SELECT id, activo FROM usuarios WHERE id = %s", (session['user_id'],))
                user = cursor.fetchone()
                if not user or not user['activo']:
                    session.clear()
                    return jsonify({'error': 'Usuario inactivo o eliminado'}), 401
        except Exception:
            return jsonify({'error': 'Error de autenticacion'}), 500
        finally:
            db.close()
        return f(*args, **kwargs)
    return decorated


def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if 'user_id' not in session:
                return jsonify({'error': 'No autorizado'}), 401
            if session.get('rol') not in roles:
                return jsonify({'error': 'Permiso denegado para este rol'}), 403
            return f(*args, **kwargs)
        return decorated
    return decorator


# ===================== AUDIT HELPER =====================

def registrar_auditoria(usuario_id, accion, tabla_afectada, registro_id=None, valor_anterior=None, valor_nuevo=None):
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("""INSERT INTO auditoria
                (usuario_id, accion, tabla_afectada, registro_id, valor_anterior, valor_nuevo, direccion_ip)
                VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                (usuario_id, accion, tabla_afectada, str(registro_id) if registro_id else None,
                 json.dumps(valor_anterior, default=str) if valor_anterior else None,
                 json.dumps(valor_nuevo, default=str) if valor_nuevo else None,
                 request.remote_addr or '127.0.0.1'))
            db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()


def notificar_cambio(tramite_id, estado, mensaje):
    socketio.emit('notificacion', {
        'tramite_id': tramite_id,
        'estado': estado,
        'mensaje': mensaje,
        'timestamp': datetime.now().isoformat()
    })
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute(
                "INSERT INTO notificaciones (tramite_id, mensaje, fecha) VALUES (%s, %s, %s)",
                (tramite_id, mensaje, datetime.now()))
            db.commit()
    except Exception:
        pass
    finally:
        db.close()


# ===================== ML MODEL LOADING =====================

classifier_area = None
classifier_prioridad = None
vectorizer = None
modelos_cargados = False


def cargar_modelos():
    global classifier_area, classifier_prioridad, vectorizer, modelos_cargados
    try:
        vec_path = os.path.join(MODELS_DIR, 'vectorizador_tfidf.pkl')
        area_path = os.path.join(MODELS_DIR, 'modelo_area_municipal.pkl')
        prio_path = os.path.join(MODELS_DIR, 'modelo_prioridad_municipal.pkl')
        if os.path.exists(vec_path) and os.path.exists(area_path) and os.path.exists(prio_path):
            vectorizer = joblib.load(vec_path)
            classifier_area = joblib.load(area_path)
            classifier_prioridad = joblib.load(prio_path)
            modelos_cargados = True
            print("Modelos .pkl cargados exitosamente")
        else:
            print("Archivos .pkl no encontrados. Usando modelo por defecto.")
            crear_modelos_defecto()
    except Exception as e:
        print(f"Error cargando modelos: {e}. Usando modelo por defecto.")
        crear_modelos_defecto()


def crear_modelos_defecto():
    global classifier_area, classifier_prioridad, vectorizer, modelos_cargados
    import pandas as pd
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.ensemble import RandomForestClassifier

    stopwords_es = [
        'el','la','los','las','un','una','unos','unas','de','del','al',
        'y','o','en','para','por','con','su','sus','mi','solicito','requiero','pido'
    ]
    datos = {
        'texto_tramite': [
            "Solicito licencia de funcionamiento comercial para abrir una botica",
            "Reporte de tuberia de agua rota con aniego e inundacion critica",
            "Vecino ha dejado desmonte bloqueando la vereda",
            "Solicito carnet de sanidad para trabajar en el mercado",
            "Denuncia por ruidos molestos de discoteca informal",
            "Cables electricos expuestos cerca a zona escolar",
            "Solicito copia certificada de partida de nacimiento",
            "Colapso total del sistema de desague en la urbanizacion",
            "Requiero exoneracion del pago de arbitrios por ser adulto mayor",
            "Solicito habilitacion urbana y constancia de posesion",
            "Poda urgente de arboles que tapan luminarias publicas",
            "Presencia de jauria de perros agresivos en el parque",
            "Solicito rectificacion de datos en acta de matrimonio",
            "Requiero fiscalizacion de establecimiento comercial",
            "Inspeccion tecnica de seguridad para local de restaurante",
            "Agujero profundo en la pista principal peligro de accidente"
        ],
        'area': [
            'Comercializacion','Obras Publicas','Fiscalizacion','Salud',
            'Fiscalizacion','Defensa Civil','Registro Civil','Obras Publicas',
            'Rentas','Desarrollo Urbano','Medio Ambiente','Salud',
            'Registro Civil','Fiscalizacion','Defensa Civil','Obras Publicas'
        ],
        'prioridad': [
            'Baja','Alta','Media','Baja','Media','Alta','Baja','Alta',
            'Baja','Media','Media','Alta','Baja','Media','Media','Alta'
        ]
    }
    df = pd.DataFrame(datos)
    vectorizer = TfidfVectorizer(stop_words=stopwords_es, lowercase=True)
    X = vectorizer.fit_transform(df['texto_tramite'])
    classifier_area = RandomForestClassifier(n_estimators=100, random_state=42)
    classifier_area.fit(X, df['area'])
    classifier_prioridad = RandomForestClassifier(n_estimators=100, random_state=42)
    classifier_prioridad.fit(X, df['prioridad'])
    modelos_cargados = True
    print("Modelos por defecto entrenados con 16 ejemplos.")


cargar_modelos()


# ===================== STATIC FILES =====================

@app.route('/')
def index():
    return send_from_directory(FRONTEND_DIR, 'index.html')


@app.route('/css/<path:filename>')
def css_files(filename):
    return send_from_directory(os.path.join(FRONTEND_DIR, 'css'), filename)


@app.route('/js/<path:filename>')
def js_files(filename):
    return send_from_directory(os.path.join(FRONTEND_DIR, 'js'), filename)


# ===================== AUTH ROUTES =====================

@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    email = (data.get('email') or '').strip().lower()
    password = (data.get('password') or '').strip()
    if not email or not password:
        return jsonify({'error': 'Email y contraseña requeridos'}), 400

    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute(
                "SELECT id, nombre, email, password_hash, rol, dni, telefono, activo FROM usuarios WHERE email = %s",
                (email,))
            user = cursor.fetchone()
        if not user:
            return jsonify({'error': 'Credenciales invalidas'}), 401
        if not user['activo']:
            return jsonify({'error': 'Usuario desactivado. Contacte al administrador.'}), 401
        try:
            stored = user['password_hash'].encode('utf-8')
            if isinstance(stored, str):
                stored = stored.encode('utf-8')
            if not bcrypt.checkpw(password.encode('utf-8'), stored):
                return jsonify({'error': 'Credenciales invalidas'}), 401
        except Exception:
            return jsonify({'error': 'Error validando credenciales'}), 500

        session.permanent = True
        session['user_id'] = user['id']
        session['nombre'] = user['nombre']
        session['email'] = user['email']
        session['rol'] = user['rol']
        session['dni'] = user['dni']

        with db.cursor() as cursor:
            cursor.execute("UPDATE usuarios SET ultimo_acceso = %s WHERE id = %s",
                           (datetime.now(), user['id']))
            db.commit()

        registrar_auditoria(user['id'], 'INICIO_SESION', 'usuarios', user['id'])

        return jsonify({
            'id': user['id'],
            'nombre': user['nombre'],
            'email': user['email'],
            'rol': user['rol'],
            'dni': user['dni']
        })
    except Exception as e:
        return jsonify({'error': f'Error del servidor: {str(e)}'}), 500
    finally:
        db.close()


@app.route('/api/auth/logout', methods=['POST'])
@login_required
def logout():
    user_id = session.get('user_id')
    rol = session.get('rol')
    registrar_auditoria(user_id, 'CIERRE_SESION', 'usuarios', user_id)
    session.clear()
    return jsonify({'message': 'Sesion cerrada exitosamente'})


@app.route('/api/auth/me', methods=['GET'])
def me():
    if 'user_id' not in session:
        return jsonify({'authenticated': False}), 200
    return jsonify({
        'authenticated': True,
        'id': session['user_id'],
        'nombre': session['nombre'],
        'email': session['email'],
        'rol': session['rol'],
        'dni': session.get('dni', '')
    })


# ===================== ML PREDICTION =====================

@app.route('/api/predict', methods=['POST'])
@login_required
def predict():
    data = request.get_json()
    texto = (data.get('texto') or '').strip()
    if not texto:
        return jsonify({'error': 'El texto del tramite es obligatorio'}), 400
    try:
        X = vectorizer.transform([texto])
        area = classifier_area.predict(X)[0]
        probas_area = classifier_area.predict_proba(X)[0]
        confianza_area = float(max(probas_area) * 100)
        prioridad = classifier_prioridad.predict(X)[0]
        probas_prio = classifier_prioridad.predict_proba(X)[0]
        confianza_prio = float(max(probas_prio) * 100)
        return jsonify({
            'area': area,
            'prioridad': prioridad,
            'confianza_area': round(confianza_area, 2),
            'confianza_prioridad': round(confianza_prio, 2)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ===================== TRAMITES =====================

@app.route('/api/tramites', methods=['GET'])
@login_required
def listar_tramites():
    filtro = request.args.get('filtro', '')
    rol = session.get('rol')
    user_id = session.get('user_id')
    db = get_db()
    try:
        with db.cursor() as cursor:
            if rol == 'Ciudadano':
                if filtro:
                    sql = """SELECT * FROM tramites WHERE usuario_creo = %s AND (texto LIKE %s OR area LIKE %s OR prioridad LIKE %s OR estado LIKE %s) ORDER BY fecha_creacion DESC"""
                    p = f'%{filtro}%'
                    cursor.execute(sql, (user_id, p, p, p, p))
                else:
                    cursor.execute("SELECT * FROM tramites WHERE usuario_creo = %s ORDER BY fecha_creacion DESC", (user_id,))
            elif rol == 'Jefe Area':
                area = session.get('area', '')
                if filtro:
                    sql = """SELECT * FROM tramites WHERE area = %s AND (texto LIKE %s OR prioridad LIKE %s OR estado LIKE %s) ORDER BY fecha_creacion DESC"""
                    p = f'%{filtro}%'
                    cursor.execute(sql, (area, p, p, p))
                else:
                    cursor.execute("SELECT * FROM tramites WHERE area = %s ORDER BY fecha_creacion DESC", (area,))
            else:
                if filtro:
                    sql = """SELECT * FROM tramites WHERE texto LIKE %s OR area LIKE %s OR prioridad LIKE %s OR estado LIKE %s OR solicitante LIKE %s ORDER BY fecha_creacion DESC"""
                    p = f'%{filtro}%'
                    cursor.execute(sql, (p, p, p, p, p))
                else:
                    cursor.execute("SELECT * FROM tramites ORDER BY fecha_creacion DESC")
            tramites = cursor.fetchall()
            for t in tramites:
                for f in ['fecha_creacion', 'fecha_actualizacion']:
                    if t.get(f):
                        t[f] = t[f].isoformat()
            return jsonify(tramites)
    finally:
        db.close()


@app.route('/api/tramites', methods=['POST'])
@login_required
def crear_tramite():
    data = request.get_json()
    texto = (data.get('texto') or '').strip()
    solicitante = (data.get('solicitante') or '').strip() or session.get('nombre', 'Anonimo')
    dni = (data.get('dni') or '').strip()
    direccion = (data.get('direccion') or '').strip()
    if not texto:
        return jsonify({'error': 'El texto del tramite es obligatorio'}), 400
    try:
        X = vectorizer.transform([texto])
        area = classifier_area.predict(X)[0]
        prioridad = classifier_prioridad.predict(X)[0]
        probas_area = classifier_area.predict_proba(X)[0]
        confianza = float(max(probas_area) * 100)
    except Exception as e:
        return jsonify({'error': f'Error en prediccion: {e}'}), 500

    tramite_id = str(uuid.uuid4())[:8]
    ahora = datetime.now()
    usuario_id = session.get('user_id')
    db = get_db()
    try:
        with db.cursor() as cursor:
            sql = """INSERT INTO tramites (id, texto, solicitante, dni, direccion, area, prioridad, estado, usuario_creo, usuario_modifico, fecha_creacion, fecha_actualizacion)
                     VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"""
            cursor.execute(sql, (tramite_id, texto, solicitante, dni, direccion, area, prioridad, 'Recibido', usuario_id, usuario_id, ahora, ahora))
            cursor.execute("INSERT INTO historial_tramites (tramite_id, estado, nota, usuario_id, fecha) VALUES (%s,%s,%s,%s,%s)",
                           (tramite_id, 'Recibido', 'Tramite registrado en el sistema', usuario_id, ahora))
            cursor.execute("""INSERT INTO resultados_ml (tramite_id, tipo_prediccion, etiqueta_predicha, confianza, fecha_prediccion)
                              VALUES (%s,'tramite_area',%s,%s,%s)""",
                           (tramite_id, area, round(confianza, 2), ahora))
            db.commit()

        registrar_auditoria(usuario_id, 'CREAR_TRAMITE', 'tramites', tramite_id,
                          None, {'texto': texto[:100], 'area': area, 'prioridad': prioridad})

        notificar_cambio(tramite_id, 'Recibido',
            f"Su tramite ha sido recibido y asignado a {area} con prioridad {prioridad}.")
        return jsonify({
            'id': tramite_id, 'texto': texto, 'solicitante': solicitante,
            'dni': dni, 'direccion': direccion, 'area': area,
            'prioridad': prioridad, 'estado': 'Recibido',
            'fecha_creacion': ahora.isoformat(), 'fecha_actualizacion': ahora.isoformat(),
            'confianza': round(confianza, 2)
        }), 201
    except Exception as e:
        db.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        db.close()


@app.route('/api/tramites/<tramite_id>', methods=['GET'])
@login_required
def obtener_tramite(tramite_id):
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT * FROM tramites WHERE id = %s", (tramite_id,))
            tramite = cursor.fetchone()
            if not tramite:
                return jsonify({'error': 'Tramite no encontrado'}), 404
            for f in ['fecha_creacion', 'fecha_actualizacion']:
                if tramite.get(f):
                    tramite[f] = tramite[f].isoformat()
            cursor.execute("SELECT * FROM historial_tramites WHERE tramite_id = %s ORDER BY fecha ASC", (tramite_id,))
            historial = cursor.fetchall()
            for h in historial:
                if h.get('fecha'):
                    h['fecha'] = h['fecha'].isoformat()
                if h.get('usuario_id'):
                    cur2 = db.cursor()
                    cur2.execute("SELECT nombre FROM usuarios WHERE id = %s", (h['usuario_id'],))
                    u = cur2.fetchone()
                    h['usuario_nombre'] = u['nombre'] if u else 'Sistema'
                    cur2.close()
            tramite['historial'] = historial
            cursor.execute("SELECT confianza FROM resultados_ml WHERE tramite_id = %s AND tipo_prediccion = 'tramite_area' ORDER BY fecha_prediccion DESC LIMIT 1", (tramite_id,))
            ml = cursor.fetchone()
            tramite['confianza'] = float(ml['confianza']) if ml else None
            return jsonify(tramite)
    finally:
        db.close()


@app.route('/api/tramites/<tramite_id>/estado', methods=['PUT'])
@login_required
def actualizar_estado(tramite_id):
    data = request.get_json()
    nuevo_estado = (data.get('estado') or '').strip()
    nota = (data.get('nota') or '').strip()
    if nuevo_estado not in ESTADOS_VALIDOS:
        return jsonify({'error': 'Estado no valido'}), 400

    rol = session.get('rol')
    if rol == 'Ciudadano':
        return jsonify({'error': 'Los ciudadanos no pueden cambiar estados'}), 403

    ahora = datetime.now()
    usuario_id = session.get('user_id')
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT id, estado FROM tramites WHERE id = %s", (tramite_id,))
            old = cursor.fetchone()
            if not old:
                return jsonify({'error': 'Tramite no encontrado'}), 404
            estado_anterior = old['estado']
            cursor.execute("UPDATE tramites SET estado = %s, fecha_actualizacion = %s, usuario_modifico = %s WHERE id = %s",
                           (nuevo_estado, ahora, usuario_id, tramite_id))
            nota_final = nota if nota else f"Estado actualizado de {estado_anterior} a: {nuevo_estado}"
            cursor.execute("INSERT INTO historial_tramites (tramite_id, estado, nota, usuario_id, fecha) VALUES (%s,%s,%s,%s,%s)",
                           (tramite_id, nuevo_estado, nota_final, usuario_id, ahora))
            db.commit()

        registrar_auditoria(usuario_id, 'ACTUALIZAR_ESTADO_TRAMITE', 'tramites', tramite_id,
                          {'estado': estado_anterior}, {'estado': nuevo_estado, 'nota': nota_final})

        notificar_cambio(tramite_id, nuevo_estado,
                        f"Su tramite {tramite_id} ha cambiado a: {nuevo_estado}. {nota_final}")

        with db.cursor() as cursor:
            cursor.execute("SELECT * FROM tramites WHERE id = %s", (tramite_id,))
            tramite = cursor.fetchone()
        for f in ['fecha_creacion', 'fecha_actualizacion']:
            if tramite.get(f):
                tramite[f] = tramite[f].isoformat()
        return jsonify(tramite)
    except Exception as e:
        db.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        db.close()


# ===================== AREAS =====================

@app.route('/api/areas', methods=['GET'])
def listar_areas():
    return jsonify(AREAS_MUNICIPALES)


# ===================== RECLUTAMIENTO (CV) =====================

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'pdf'}


def extraer_texto_pdf(filepath):
    from pdfminer.high_level import extract_text
    try:
        text = extract_text(filepath)
        return text.strip()
    except Exception as e:
        print(f"Error extrayendo PDF: {e}")
        return ""


def analizar_cv_completo(perfil, curriculum_texto, postulante_id=None):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    import numpy as np

    def tokenizar(texto):
        return set(re.findall(r'\b[a-záéíóúüñ]{4,}\b', texto.lower()))

    tokens_perfil = tokenizar(perfil)
    tokens_cv = tokenizar(curriculum_texto)
    interseccion = tokens_perfil & tokens_cv
    union = tokens_perfil | tokens_cv
    similitud = len(interseccion) / len(union) if union else 0

    palabras_clave = {
        'experiencia','años','técnico','profesional','ingeniería','soporte','redes',
        'desarrollo','sistemas','informática','administración','contabilidad','derecho',
        'educación','salud','gestión','proyectos','pública','finanzas','recursos',
        'humanos','logística','marketing','ventas','producción','calidad','investigación'
    }
    coincidencias_clave = len(tokens_cv & palabras_clave)
    cobertura = coincidencias_clave / len(palabras_clave)

    mencion_experiencia = bool(re.search(r'\d+\s*(años|anos|meses)\s+(de\s+)?experiencia', curriculum_texto.lower()))
    anos_experiencia = 0
    exp_match = re.search(r'(\d+)\s*(años|anos)\s+(de\s+)?experiencia', curriculum_texto.lower())
    if exp_match:
        anos_experiencia = int(exp_match.group(1))

    mencion_formacion = bool(re.search(
        r'(universidad|instituto|técnico\s*superior|bachiller|titulado|egresado|maestría|doctorado|diplomado)',
        curriculum_texto.lower()))
    tiene_correo = bool(re.search(r'[\w.+-]+@[\w-]+\.[\w.-]+', curriculum_texto))
    tiene_telefono = bool(re.search(r'(\+?\d{1,3}[-.]?)?\d{9,10}', curriculum_texto))

    puntaje_experiencia = min(100, (70 if mencion_experiencia else 20) + int(coincidencias_clave * 5) + min(anos_experiencia * 5, 20))
    puntaje_formacion = min(100, (70 if mencion_formacion else 20) + (20 if cobertura > 0.3 else 0))
    puntaje_similitud = round(similitud * 100, 2)
    puntaje_total = int(puntaje_similitud * 0.35 + puntaje_experiencia * 0.35 + puntaje_formacion * 0.30)
    puntaje_total = max(0, min(100, puntaje_total))

    if puntaje_total >= 70:
        recomendacion = "Apto"
        nivel = "alto"
        estado_candidato = "Apto"
    elif puntaje_total >= 40:
        recomendacion = "En evaluacion"
        nivel = "medio"
        estado_candidato = "En evaluacion"
    else:
        recomendacion = "No apto"
        nivel = "bajo"
        estado_candidato = "No apto"

    confianza = round(puntaje_total * 0.85 + (similitud * 15), 2)

    estudios = ""
    est_match = re.search(r'(estudios|formación|formacion|educación|educacion)[:\s]*(.+?)(?:\.|$)', curriculum_texto, re.IGNORECASE | re.DOTALL)
    if est_match:
        estudios = est_match.group(2).strip()[:500]

    certs = []
    cert_match = re.findall(r'(certificaci[oó]n|curso|diplomado)[:\s]*(.+?)(?:\.|$)', curriculum_texto, re.IGNORECASE)
    if cert_match:
        certs = [c[1].strip() for c in cert_match[:5]]

    habilidades = list(tokens_cv & palabras_clave)

    result = {
        'puntaje_total': puntaje_total,
        'puntaje_experiencia': puntaje_experiencia,
        'puntaje_formacion': puntaje_formacion,
        'similitud_textual': puntaje_similitud,
        'coincidencias_clave': coincidencias_clave,
        'tokens_coincidentes': list(interseccion)[:20],
        'recomendacion': recomendacion,
        'nivel': nivel,
        'estado_candidato': estado_candidato,
        'confianza': confianza,
        'tiene_correo': tiene_correo,
        'tiene_telefono': tiene_telefono,
        'anos_experiencia': anos_experiencia,
        'mencion_formacion': mencion_formacion,
        'estudios': estudios,
        'certificaciones': certs,
        'habilidades': habilidades[:15],
        'similitud_coseno': round(similitud * 100, 2)
    }
    return result


@app.route('/api/reclutamiento/postulantes', methods=['GET'])
@login_required
def listar_postulantes():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT p.*, c.nombre_archivo, c.experiencia_anos, c.estudios, c.habilidades "
                          "FROM postulantes p LEFT JOIN curriculums c ON c.postulante_id = p.id "
                          "ORDER BY p.fecha_postulacion DESC")
            postulantes = cursor.fetchall()
            for p in postulantes:
                for f in ['fecha_postulacion', 'fecha_actualizacion', 'fecha_carga']:
                    if f in p and p.get(f):
                        p[f] = p[f].isoformat() if hasattr(p[f], 'isoformat') else str(p[f])
                if p.get('confianza'):
                    p['confianza'] = float(p['confianza'])
            return jsonify(postulantes)
    finally:
        db.close()


@app.route('/api/reclutamiento/postulantes/<int:postulante_id>', methods=['GET'])
@login_required
def obtener_postulante(postulante_id):
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT p.*, c.nombre_archivo, c.contenido_texto, c.experiencia_anos, "
                          "c.estudios, c.certificaciones, c.habilidades, c.fecha_carga "
                          "FROM postulantes p LEFT JOIN curriculums c ON c.postulante_id = p.id "
                          "WHERE p.id = %s", (postulante_id,))
            postulante = cursor.fetchone()
            if not postulante:
                return jsonify({'error': 'Postulante no encontrado'}), 404
            for f in ['fecha_postulacion', 'fecha_actualizacion', 'fecha_carga']:
                if f in postulante and postulante.get(f):
                    postulante[f] = postulante[f].isoformat() if hasattr(postulante[f], 'isoformat') else str(postulante[f])
            if postulante.get('confianza'):
                postulante['confianza'] = float(postulante['confianza'])
            cursor.execute("SELECT * FROM resultados_ml WHERE curriculum_id IN "
                          "(SELECT id FROM curriculums WHERE postulante_id = %s) ORDER BY fecha_prediccion DESC",
                          (postulante_id,))
            ml = cursor.fetchall()
            for m in ml:
                if m.get('fecha_prediccion'):
                    m['fecha_prediccion'] = m['fecha_prediccion'].isoformat()
                if m.get('confianza'):
                    m['confianza'] = float(m['confianza'])
            postulante['resultados_ml'] = ml
            return jsonify(postulante)
    finally:
        db.close()


@app.route('/api/reclutamiento/analizar', methods=['POST'])
@login_required
def analizar_curriculo():
    data = request.get_json()
    perfil = (data.get('perfil') or '').strip()
    curriculum = (data.get('curriculum') or '').strip()
    nombre = (data.get('nombre') or '').strip()
    email = (data.get('email') or '').strip()
    telefono = (data.get('telefono') or '').strip()
    dni = (data.get('dni') or '').strip()
    puesto = (data.get('puesto') or '').strip()
    postulante_id = data.get('postulante_id')

    if not perfil or not curriculum:
        return jsonify({'error': 'Perfil y curriculum son obligatorios'}), 400

    result = analizar_cv_completo(perfil, curriculum, postulante_id)
    usuario_id = session.get('user_id')
    db = get_db()
    try:
        if postulante_id:
            with db.cursor() as cursor:
                sql = """UPDATE postulantes SET estado=%s, puntaje_total=%s, confianza=%s,
                        fecha_actualizacion=%s WHERE id=%s"""
                cursor.execute(sql, (result['estado_candidato'], result['puntaje_total'],
                                    result['confianza'], datetime.now(), postulante_id))
                cursor.execute("SELECT id FROM curriculums WHERE postulante_id = %s ORDER BY fecha_carga DESC LIMIT 1", (postulante_id,))
                cv = cursor.fetchone()
                if cv:
                    cursor.execute("""UPDATE curriculums SET contenido_texto=%s, experiencia_anos=%s, estudios=%s,
                            certificaciones=%s, habilidades=%s WHERE id=%s""",
                        (curriculum[:10000], result['anos_experiencia'],
                         result['estudios'], json.dumps(result['certificaciones']),
                         json.dumps(result['habilidades']), cv['id']))
                db.commit()
        elif nombre and puesto:
            with db.cursor() as cursor:
                cursor.execute("""INSERT INTO postulantes (nombre, email, telefono, dni, puesto_postula,
                        estado, puntaje_total, confianza, fecha_postulacion, fecha_actualizacion)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (nombre, email, telefono, dni if dni else None, puesto,
                     result['estado_candidato'], result['puntaje_total'], result['confianza'],
                     datetime.now(), datetime.now()))
                new_id = cursor.lastrowid
                cursor.execute("""INSERT INTO curriculums (postulante_id, nombre_archivo, contenido_texto,
                        experiencia_anos, estudios, certificaciones, habilidades, fecha_carga)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (new_id, 'texto_ingresado.txt', curriculum[:10000], result['anos_experiencia'],
                     result['estudios'], json.dumps(result['certificaciones']),
                     json.dumps(result['habilidades']), datetime.now()))
                result['postulante_id'] = new_id
                cursor.execute("""INSERT INTO resultados_ml (curriculum_id, tipo_prediccion, etiqueta_predicha, confianza, detalle_json, fecha_prediccion)
                        VALUES (%s,'curriculum',%s,%s,%s,%s)""",
                    (cursor.lastrowid, result['estado_candidato'], result['confianza'],
                     json.dumps({
                         'puntaje_total': result['puntaje_total'],
                         'puntaje_experiencia': result['puntaje_experiencia'],
                         'puntaje_formacion': result['puntaje_formacion'],
                         'similitud_textual': result['similitud_textual']
                     }), datetime.now()))
                db.commit()
                registrar_auditoria(usuario_id, 'CREAR_POSTULANTE', 'postulantes', new_id,
                                  None, {'nombre': nombre, 'puesto': puesto, 'puntaje': result['puntaje_total']})
        else:
            db.commit()
            result['postulante_id'] = None

        return jsonify(result)
    except Exception as e:
        db.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        db.close()


@app.route('/api/reclutamiento/upload', methods=['POST'])
@login_required
def upload_curriculo():
    if 'file' not in request.files:
        return jsonify({'error': 'No se envio ningun archivo'}), 400
    file = request.files['file']
    if file.filename == '' or not allowed_file(file.filename):
        return jsonify({'error': 'Solo se permiten archivos PDF'}), 400

    filename = f"{uuid.uuid4().hex}_{file.filename}"
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    file.save(filepath)

    texto_extraido = extraer_texto_pdf(filepath)
    if not texto_extraido:
        return jsonify({'error': 'No se pudo extraer texto del PDF. Asegurate de que no sea un documento escaneado.'}), 400

    perfil = request.form.get('perfil', '')
    nombre = request.form.get('nombre', '')
    email = request.form.get('email', '')
    telefono = request.form.get('telefono', '')
    dni = request.form.get('dni', '')
    puesto = request.form.get('puesto', '')

    result = analizar_cv_completo(perfil, texto_extraido)
    usuario_id = session.get('user_id')
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("""INSERT INTO postulantes (nombre, email, telefono, dni, puesto_postula,
                    estado, puntaje_total, confianza, fecha_postulacion, fecha_actualizacion)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (nombre or 'Anonimo', email, telefono, dni if dni else None, puesto or perfil[:100],
                 result['estado_candidato'], result['puntaje_total'], result['confianza'],
                 datetime.now(), datetime.now()))
            postulante_id = cursor.lastrowid
            cursor.execute("""INSERT INTO curriculums (postulante_id, nombre_archivo, contenido_texto,
                    experiencia_anos, estudios, certificaciones, habilidades, fecha_carga)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                (postulante_id, filename, texto_extraido[:10000], result['anos_experiencia'],
                 result['estudios'], json.dumps(result['certificaciones']),
                 json.dumps(result['habilidades']), datetime.now()))
            curr_id = cursor.lastrowid
            cursor.execute("""INSERT INTO resultados_ml (curriculum_id, tipo_prediccion, etiqueta_predicha, confianza, detalle_json, fecha_prediccion)
                    VALUES (%s,'curriculum',%s,%s,%s,%s)""",
                (curr_id, result['estado_candidato'], result['confianza'],
                 json.dumps({
                     'puntaje_total': result['puntaje_total'],
                     'puntaje_experiencia': result['puntaje_experiencia'],
                     'puntaje_formacion': result['puntaje_formacion'],
                     'similitud_textual': result['similitud_textual']
                 }), datetime.now()))
            db.commit()
            registrar_auditoria(usuario_id, 'SUBIR_CURRICULUM', 'curriculums', curr_id,
                              None, {'nombre': nombre, 'archivo': filename, 'puntaje': result['puntaje_total']})
        result['postulante_id'] = postulante_id
        result['archivo'] = filename
        return jsonify(result), 201
    except Exception as e:
        db.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        db.close()


@app.route('/api/reclutamiento/postulantes/<int:id>/estado', methods=['PUT'])
@login_required
def actualizar_estado_postulante(id):
    data = request.get_json()
    nuevo_estado = (data.get('estado') or '').strip()
    estados_validos_post = ['Apto', 'En evaluacion', 'No apto', 'Preseleccionado', 'Entrevistado', 'Contratado', 'Descartado']
    if nuevo_estado not in estados_validos_post:
        return jsonify({'error': 'Estado no valido'}), 400

    usuario_id = session.get('user_id')
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT id, estado FROM postulantes WHERE id = %s", (id,))
            old = cursor.fetchone()
            if not old:
                return jsonify({'error': 'Postulante no encontrado'}), 404
            cursor.execute("UPDATE postulantes SET estado=%s, fecha_actualizacion=%s WHERE id=%s",
                          (nuevo_estado, datetime.now(), id))
            db.commit()
            registrar_auditoria(usuario_id, 'ACTUALIZAR_ESTADO_POSTULANTE', 'postulantes', id,
                              {'estado': old['estado']}, {'estado': nuevo_estado})
            return jsonify({'message': 'Estado actualizado', 'estado': nuevo_estado})
    except Exception as e:
        db.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        db.close()


# ===================== DASHBOARD ANALYTICS =====================

@app.route('/api/analytics', methods=['GET'])
@login_required
def analytics():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) AS total FROM tramites")
            total = cursor.fetchone()['total']
            if total == 0:
                return jsonify({
                    'total': 0, 'por_area': {}, 'por_prioridad': {}, 'por_estado': {},
                    'pendientes': 0, 'resueltos': 0, 'criticos': 0, 'tiempo_promedio': 0,
                    'por_mes': {}, 'eficiencia': 0
                })

            cursor.execute("SELECT area, COUNT(*) AS count FROM tramites GROUP BY area ORDER BY count DESC")
            por_area = {r['area']: r['count'] for r in cursor.fetchall()}
            cursor.execute("SELECT prioridad, COUNT(*) AS count FROM tramites GROUP BY prioridad")
            por_prioridad = {r['prioridad']: r['count'] for r in cursor.fetchall()}
            cursor.execute("SELECT estado, COUNT(*) AS count FROM tramites GROUP BY estado")
            por_estado = {r['estado']: r['count'] for r in cursor.fetchall()}

            pendientes = sum(v for k, v in por_estado.items() if k in ('Recibido', 'En Proceso', 'Derivado', 'Observado'))
            resueltos = sum(v for k, v in por_estado.items() if k in ('Completado', 'Archivado'))
            criticos = sum(v for k, v in por_prioridad.items() if k == 'Alta')

            cursor.execute("""SELECT DATE_FORMAT(fecha_creacion, '%%Y-%%m') as mes, COUNT(*) as count
                            FROM tramites GROUP BY mes ORDER BY mes""")
            por_mes = {r['mes']: r['count'] for r in cursor.fetchall()}

            cursor.execute("""SELECT TIMESTAMPDIFF(HOUR, MIN(fecha_creacion), MAX(fecha_actualizacion)) / COUNT(*) as promedio
                            FROM tramites WHERE estado = 'Completado'""")
            row = cursor.fetchone()
            tiempo_promedio = round(float(row['promedio']), 1) if row and row['promedio'] else 0

            eficiencia = round((resueltos / total * 100), 1) if total > 0 else 0

            return jsonify({
                'total': total,
                'por_area': por_area,
                'por_prioridad': por_prioridad,
                'por_estado': por_estado,
                'pendientes': pendientes,
                'resueltos': resueltos,
                'criticos': criticos,
                'tiempo_promedio': tiempo_promedio,
                'por_mes': por_mes,
                'eficiencia': eficiencia
            })
    finally:
        db.close()


@app.route('/api/notificaciones', methods=['GET'])
@login_required
def listar_notificaciones():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT * FROM notificaciones ORDER BY fecha DESC LIMIT 50")
            notifs = cursor.fetchall()
            for n in notifs:
                if n.get('fecha'):
                    n['fecha'] = n['fecha'].isoformat()
            return jsonify(notifs)
    finally:
        db.close()


@app.route('/api/notificaciones/leer', methods=['PUT'])
@login_required
def marcar_notificaciones_leidas():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("UPDATE notificaciones SET leida = 1 WHERE leida = 0")
            db.commit()
        return jsonify({'message': 'Notificaciones marcadas como leidas'})
    except Exception as e:
        db.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        db.close()


# ===================== USER MANAGEMENT (ADMIN) =====================

@app.route('/api/usuarios', methods=['GET'])
@login_required
@role_required('Administrador')
def listar_usuarios():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT id, nombre, email, rol, dni, telefono, activo, ultimo_acceso, fecha_creacion FROM usuarios ORDER BY fecha_creacion DESC")
            usuarios = cursor.fetchall()
            for u in usuarios:
                for f in ['ultimo_acceso', 'fecha_creacion']:
                    if u.get(f):
                        u[f] = u[f].isoformat() if hasattr(u[f], 'isoformat') else str(u[f])
            return jsonify(usuarios)
    finally:
        db.close()


@app.route('/api/usuarios', methods=['POST'])
@login_required
@role_required('Administrador')
def crear_usuario():
    data = request.get_json()
    nombre = (data.get('nombre') or '').strip()
    email = ((data.get('email') or '').strip()).lower()
    password = data.get('password', '')
    rol = (data.get('rol') or '').strip()
    dni = (data.get('dni') or '').strip()

    if not nombre or not email or not password or rol not in ROLES_VALIDOS:
        return jsonify({'error': 'Todos los campos son obligatorios y el rol debe ser valido'}), 400
    if len(password) < 6:
        return jsonify({'error': 'La contraseña debe tener al menos 6 caracteres'}), 400

    password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT id FROM usuarios WHERE email = %s", (email,))
            if cursor.fetchone():
                return jsonify({'error': 'El email ya esta registrado'}), 400
            cursor.execute("""INSERT INTO usuarios (nombre, email, password_hash, rol, dni)
                            VALUES (%s,%s,%s,%s,%s)""",
                          (nombre, email, password_hash, rol, dni if dni else None))
            db.commit()
            new_id = cursor.lastrowid
        registrar_auditoria(session['user_id'], 'CREAR_USUARIO', 'usuarios', new_id,
                          None, {'nombre': nombre, 'email': email, 'rol': rol})
        return jsonify({'message': 'Usuario creado exitosamente', 'id': new_id}), 201
    except Exception as e:
        db.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        db.close()


@app.route('/api/usuarios/<int:id>', methods=['PUT'])
@login_required
@role_required('Administrador')
def actualizar_usuario(id):
    data = request.get_json()
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT id, nombre, email, rol, activo FROM usuarios WHERE id = %s", (id,))
            old = cursor.fetchone()
            if not old:
                return jsonify({'error': 'Usuario no encontrado'}), 404

            nombre = (data.get('nombre') or old['nombre']).strip()
            email = ((data.get('email') or old['email']).strip()).lower()
            rol = data.get('rol', old['rol'])
            activo = data.get('activo', old['activo'])
            password = data.get('password', '')

            if rol not in ROLES_VALIDOS:
                return jsonify({'error': 'Rol no valido'}), 400

            if password:
                pw_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
                cursor.execute("""UPDATE usuarios SET nombre=%s, email=%s, password_hash=%s, rol=%s, activo=%s WHERE id=%s""",
                              (nombre, email, pw_hash, rol, activo, id))
            else:
                cursor.execute("""UPDATE usuarios SET nombre=%s, email=%s, rol=%s, activo=%s WHERE id=%s""",
                              (nombre, email, rol, activo, id))
            db.commit()
        registrar_auditoria(session['user_id'], 'ACTUALIZAR_USUARIO', 'usuarios', id,
                          {'nombre': old['nombre'], 'rol': old['rol']},
                          {'nombre': nombre, 'rol': rol, 'activo': activo})
        return jsonify({'message': 'Usuario actualizado exitosamente'})
    except Exception as e:
        db.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        db.close()


# ===================== REPORTES (PDF & EXCEL) =====================

@app.route('/api/reportes/tramites/pdf', methods=['GET'])
@login_required
def reporte_tramites_pdf():
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas
    from reportlab.lib import colors
    from reportlab.platypus import Table, TableStyle, Paragraph
    from reportlab.lib.styles import getSampleStyleSheet

    filtro = request.args.get('filtro', '')
    db = get_db()
    try:
        with db.cursor() as cursor:
            if filtro:
                p = f'%{filtro}%'
                cursor.execute("""SELECT id, texto, solicitante, area, prioridad, estado, fecha_creacion
                                FROM tramites WHERE texto LIKE %s OR area LIKE %s OR estado LIKE %s
                                ORDER BY fecha_creacion DESC""", (p, p, p))
            else:
                cursor.execute("SELECT id, texto, solicitante, area, prioridad, estado, fecha_creacion FROM tramites ORDER BY fecha_creacion DESC")
            tramites = cursor.fetchall()
    finally:
        db.close()

    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=landscape(A4))
    width, height = landscape(A4)
    styles = getSampleStyleSheet()

    c.setFont("Helvetica-Bold", 16)
    c.drawString(30, height - 40, "Municipalidad Provincial de Yau")
    c.setFont("Helvetica", 10)
    c.drawString(30, height - 58, f"Reporte de Tramites - Generado: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    c.setFont("Helvetica", 8)
    c.drawString(30, height - 72, f"Total: {len(tramites)} tramites")

    data = [['ID', 'Solicitante', 'Area', 'Prioridad', 'Estado', 'Fecha']]
    for t in tramites:
        fecha = t['fecha_creacion'].strftime('%d/%m/%Y') if t.get('fecha_creacion') else ''
        texto = (t['texto'][:60] + '...') if len(t.get('texto', '')) > 60 else t.get('texto', '')
        data.append([t['id'], t['solicitante'][:25], t['area'], t['prioridad'], t['estado'], fecha])

    table = Table(data, colWidths=[70, 80, 80, 60, 60, 70])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3a5f')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTSIZE', (0, 0), (-1, -1), 7),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')])
    ]))
    table.wrapOn(c, width, height)
    table.drawOn(c, 20, height - 100 - len(data) * 14)

    c.save()
    buffer.seek(0)
    response = make_response(buffer.read())
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = 'attachment; filename=reporte_tramites.pdf'
    return response


@app.route('/api/reportes/tramites/excel', methods=['GET'])
@login_required
def reporte_tramites_excel():
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment

    filtro = request.args.get('filtro', '')
    db = get_db()
    try:
        with db.cursor() as cursor:
            if filtro:
                p = f'%{filtro}%'
                cursor.execute("""SELECT * FROM tramites WHERE texto LIKE %s OR area LIKE %s OR estado LIKE %s
                                ORDER BY fecha_creacion DESC""", (p, p, p))
            else:
                cursor.execute("SELECT * FROM tramites ORDER BY fecha_creacion DESC")
            tramites = cursor.fetchall()
    finally:
        db.close()

    wb = Workbook()
    ws = wb.active
    ws.title = "Tramites"

    header_font = Font(bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill(start_color="1e3a5f", end_color="1e3a5f", fill_type="solid")
    headers = ['ID', 'Solicitante', 'DNI', 'Direccion', 'Descripcion', 'Area', 'Prioridad', 'Estado', 'Fecha Creacion', 'Ultima Actualizacion']
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center')

    for row, t in enumerate(tramites, 2):
        ws.cell(row=row, column=1, value=t['id'])
        ws.cell(row=row, column=2, value=t.get('solicitante', ''))
        ws.cell(row=row, column=3, value=t.get('dni', ''))
        ws.cell(row=row, column=4, value=t.get('direccion', ''))
        ws.cell(row=row, column=5, value=t.get('texto', ''))
        ws.cell(row=row, column=6, value=t.get('area', ''))
        ws.cell(row=row, column=7, value=t.get('prioridad', ''))
        ws.cell(row=row, column=8, value=t.get('estado', ''))
        ws.cell(row=row, column=9, value=t['fecha_creacion'].strftime('%d/%m/%Y %H:%M') if t.get('fecha_creacion') else '')
        ws.cell(row=row, column=10, value=t['fecha_actualizacion'].strftime('%d/%m/%Y %H:%M') if t.get('fecha_actualizacion') else '')

    for col in range(1, len(headers) + 1):
        ws.column_dimensions[chr(64 + col)].width = 20

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    response = make_response(buffer.read())
    response.headers['Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    response.headers['Content-Disposition'] = 'attachment; filename=reporte_tramites.xlsx'
    return response


@app.route('/api/reportes/postulantes/pdf', methods=['GET'])
@login_required
def reporte_postulantes_pdf():
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.pdfgen import canvas
    from reportlab.lib import colors
    from reportlab.platypus import Table, TableStyle

    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("""SELECT p.id, p.nombre, p.email, p.puesto_postula, p.estado, p.puntaje_total, p.confianza, p.fecha_postulacion
                            FROM postulantes p ORDER BY p.fecha_postulacion DESC""")
            postulantes = cursor.fetchall()
    finally:
        db.close()

    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=landscape(A4))
    width, height = landscape(A4)

    c.setFont("Helvetica-Bold", 16)
    c.drawString(30, height - 40, "Municipalidad Provincial de Yau - Reporte de Postulantes")
    c.setFont("Helvetica", 10)
    c.drawString(30, height - 58, f"Generado: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    c.drawString(30, height - 72, f"Total: {len(postulantes)} postulantes")

    data = [['ID', 'Nombre', 'Puesto', 'Estado', 'Puntaje', 'Confianza', 'Fecha']]
    for t in postulantes:
        fecha = t['fecha_postulacion'].strftime('%d/%m/%Y') if t.get('fecha_postulacion') else ''
        data.append([str(t['id']), t['nombre'][:25], t['puesto_postula'][:25],
                    t['estado'], str(t['puntaje_total']), f"{float(t['confianza']):.1f}%" if t.get('confianza') else '0%', fecha])

    table = Table(data, colWidths=[40, 120, 120, 80, 60, 60, 70])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3a5f')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8f9fa')])
    ]))
    table.wrapOn(c, width, height)
    table.drawOn(c, 20, height - 100 - len(data) * 16)
    c.save()
    buffer.seek(0)
    response = make_response(buffer.read())
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = 'attachment; filename=reporte_postulantes.pdf'
    return response


@app.route('/api/reportes/postulantes/excel', methods=['GET'])
@login_required
def reporte_postulantes_excel():
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment

    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("""SELECT p.*, c.nombre_archivo, c.experiencia_anos, c.habilidades
                            FROM postulantes p LEFT JOIN curriculums c ON c.postulante_id = p.id
                            ORDER BY p.fecha_postulacion DESC""")
            postulantes = cursor.fetchall()
    finally:
        db.close()

    wb = Workbook()
    ws = wb.active
    ws.title = "Postulantes"

    header_font = Font(bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill(start_color="1e3a5f", end_color="1e3a5f", fill_type="solid")
    headers = ['ID', 'Nombre', 'Email', 'Telefono', 'DNI', 'Puesto', 'Estado', 'Puntaje', 'Confianza', 'Archivo CV', 'Experiencia', 'Habilidades', 'Fecha Postulacion']
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center')

    for row, t in enumerate(postulantes, 2):
        ws.cell(row=row, column=1, value=t['id'])
        ws.cell(row=row, column=2, value=t.get('nombre', ''))
        ws.cell(row=row, column=3, value=t.get('email', ''))
        ws.cell(row=row, column=4, value=t.get('telefono', ''))
        ws.cell(row=row, column=5, value=t.get('dni', ''))
        ws.cell(row=row, column=6, value=t.get('puesto_postula', ''))
        ws.cell(row=row, column=7, value=t.get('estado', ''))
        ws.cell(row=row, column=8, value=t.get('puntaje_total', 0))
        ws.cell(row=row, column=9, value=float(t['confianza']) if t.get('confianza') else 0)
        ws.cell(row=row, column=10, value=t.get('nombre_archivo', ''))
        ws.cell(row=row, column=11, value=float(t.get('experiencia_anos', 0)))
        ws.cell(row=row, column=12, value=t.get('habilidades', ''))
        ws.cell(row=row, column=13, value=t['fecha_postulacion'].strftime('%d/%m/%Y') if t.get('fecha_postulacion') else '')

    for col in range(1, len(headers) + 1):
        ws.column_dimensions[chr(64 + col)].width = 18

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    response = make_response(buffer.read())
    response.headers['Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    response.headers['Content-Disposition'] = 'attachment; filename=reporte_postulantes.xlsx'
    return response


# ===================== SOCKET.IO =====================

@socketio.on('connect')
def handle_connect():
    emit('connected', {'message': 'Conectado al sistema de notificaciones'})


@socketio.on('solicitar_tramite')
def handle_solicitar_tramite(data):
    tramite_id = data.get('tramite_id')
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("SELECT * FROM tramites WHERE id = %s", (tramite_id,))
            tramite = cursor.fetchone()
            if tramite:
                for f in ['fecha_creacion', 'fecha_actualizacion']:
                    if tramite.get(f):
                        tramite[f] = tramite[f].isoformat()
                emit('tramite_detalle', tramite)
    finally:
        db.close()


# ===================== ML METRICS =====================

@app.route('/api/ml/metricas', methods=['GET'])
@login_required
def obtener_metricas_ml():
    metrics_path = os.path.join(MODELS_DIR, 'metricas_modelo.json')
    if os.path.exists(metrics_path):
        with open(metrics_path, 'r', encoding='utf-8') as f:
            metricas = json.load(f)
        return jsonify(metricas)
    return jsonify({'error': 'No hay metricas disponibles. Ejecute entrenar_modelo.py primero.'}), 404


# ===================== AUDITORIA VIEW =====================

@app.route('/api/auditoria', methods=['GET'])
@login_required
@role_required('Administrador')
def listar_auditoria():
    db = get_db()
    try:
        with db.cursor() as cursor:
            cursor.execute("""SELECT a.*, u.nombre as usuario_nombre
                            FROM auditoria a LEFT JOIN usuarios u ON u.id = a.usuario_id
                            ORDER BY a.fecha DESC LIMIT 200""")
            rows = cursor.fetchall()
            for r in rows:
                for f in ['fecha']:
                    if r.get(f):
                        r[f] = r[f].isoformat() if hasattr(r[f], 'isoformat') else str(r[f])
                for f in ['valor_anterior', 'valor_nuevo']:
                    if r.get(f) and isinstance(r[f], str):
                        try:
                            r[f] = json.loads(r[f])
                        except:
                            pass
            return jsonify(rows)
    finally:
        db.close()


# ===================== MAIN =====================

if __name__ == '__main__':
    print("=" * 60)
    print("  SISTEMA DE GESTION DOCUMENTAL INTELIGENTE")
    print("  MUNICIPALIDAD PROVINCIAL DE YAU")
    print("=" * 60)
    print(f"  Base de datos: {DB_CONFIG['database']} en {DB_CONFIG['host']}")
    print(f"  Modelos ML: {'CARGADOS' if modelos_cargados else 'NO DISPONIBLES'}")
    print(f"  Servidor: http://127.0.0.1:5000")
    print("  Credenciales por defecto:")
    print("    Admin: admin@muniyau.gob.pe / admin123")
    print("    Recepcion: recepcion@muniyau.gob.pe / admin123")
    print("=" * 60)
    socketio.run(app, host='127.0.0.1', port=5000, debug=True)
