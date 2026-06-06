import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from app import app, socketio

if __name__ == '__main__':
    print("=" * 60)
    print("  SISTEMA DE GESTION DOCUMENTAL INTELIGENTE")
    print("  MUNICIPALIDAD PROVINCIAL DE YAU")
    print("=" * 60)
    print()
    print("  INSTRUCCIONES:")
    print()
    print("  1. Importa backend/database.sql en phpMyAdmin o MySQL CLI")
    print("  2. Ajusta credenciales en backend/config.py")
    print("  3. Entrena modelos ML:")
    print("       cd backend")
    print("       python entrenar_modelo.py")
    print("  4. Inicia la app:")
    print("       python run.py")
    print()
    print("  5. Abre en tu navegador: http://127.0.0.1:5000")
    print()
    print("  CREDENCIALES POR DEFECTO:")
    print("    Administrador:  admin@muniyau.gob.pe / admin123")
    print("    Recepcionista:  recepcion@muniyau.gob.pe / admin123")
    print("    Jefe Area:      jefatura@muniyau.gob.pe / admin123")
    print("    Ciudadano:      ciudadano@mail.com / admin123")
    print("=" * 60)
    socketio.run(app, host='127.0.0.1', port=5000, debug=True)
