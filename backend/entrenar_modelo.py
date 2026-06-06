import os
import sys
import json
import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
import joblib

MODELS_DIR = os.path.join(os.path.dirname(__file__), 'models')
os.makedirs(MODELS_DIR, exist_ok=True)

stopwords_es = [
    'el','la','los','las','un','una','unos','unas','de','del','al',
    'y','o','en','para','por','con','su','sus','mi','tu','que',
    'es','se','no','lo','le','ya','este','esta','entre','pero',
    'solicito','requiero','pido','necesito','solicitamos','requerimos'
]


def generar_dataset():
    plantillas = {
        'Comercializacion': [
            "Solicito licencia de funcionamiento para abrir un negocio de venta de productos naturales",
            "Requiero autorizacion municipal para instalar un kiosco de periodicos",
            "Pido renovacion de licencia comercial para bodega",
            "Solicito permiso para venta ambulatoria de frutas en la alameda",
            "Tramite de licencia para restaurante turistico en el centro",
            "Registro de negocio de artesanias para la feria municipal",
            "Solicito autorizacion para eventos comerciales en plaza de armas",
            "Licencia para taller mecanico en la avenida principal",
            "Permiso para instalacion de modulo de venta de emoliente",
            "Autorizacion para panaderia artesanal en el barrio residencial",
            "Solicito cambio de giro comercial de bazar a libreria",
            "Renovacion de patente para farmacia",
            "Licencia de funcionamiento para peluqueria canina",
            "Permiso para venta de comida rapida en feria gastronomica",
            "Registro de negocio de hospedaje rural",
            "Solicito permiso para ferreteria en zona comercial",
            "Autorizacion para taller de costura en domicilio",
            "Licencia para distribuidora de abarrotes",
            "Permiso para cabina de internet y servicios",
            "Solicito licencia para tienda de ropa deportiva",
            "Registro de empresa de catering para eventos",
            "Licencia comercial para bodega en la urbanizacion",
            "Solicito permiso para venta de helados artesanales",
            "Autorizacion para servicio de lavanderia",
            "Permiso para taller de reparacion de electrodomesticos",
        ],
        'Defensa Civil': [
            "Inspeccion tecnica de seguridad para edificio de 5 pisos",
            "Reporte de cableado electrico expuesto en zona escolar",
            "Solicito certificado de defensa civil para local comercial",
            "Evaluacion de riesgos en mercado municipal",
            "Denuncia por edificio sin condiciones de seguridad contra incendios",
            "Inspeccion urgente por deslizamiento de tierra en cerro",
            "Reporte de escalera de emergencia obstruida en local",
            "Solicito simulacro de sismo para institucion educativa",
            "Evaluacion tecnica de muro de contencion en riesgo",
            "Reporte de gas propano mal almacenado en restaurante",
            "Inspeccion post sismo en viviendas del centro historico",
            "Solicito plan de evacuacion para centro cultural",
            "Reporte de tanque de agua elevado en mal estado",
            "Evaluacion de seguridad en estadio municipal",
            "Inspeccion de instalaciones electricas en local nocturno",
            "Reporte de material inflamable en deposito clandestino",
            "Certificado de seguridad para eventos masivos",
            "Inspeccion de puertas de emergencia en centro comercial",
            "Reporte de construccion sin permiso que afecta seguridad",
            "Evaluacion de riesgo de incendio en deposito municipal",
            "Solicito inspeccion de gasfiteria en local de comida",
            "Reporte de estructura metalica oxidada en parque infantil",
            "Inspeccion de sistema de rociadores en fabrica",
            "Evaluacion de seguridad en terminal terrestre",
            "Reporte de pozo sin tapa en via publica",
        ],
        'Desarrollo Urbano': [
            "Solicito certificado de posesion para terreno en la asociacion",
            "Tramite de habilitacion urbana para nuevo conjunto habitacional",
            "Solicito constancia de numeracion para mi vivienda",
            "Permiso para construccion de muro perimetrico de 3 metros",
            "Solicito convalidacion de edificacion existente",
            "Tramite de licencia de obra para ampliacion de vivienda",
            "Certificado de alineamiento para construccion en avenida",
            "Solicito autorizacion para demolicion de vivienda antigua",
            "Constancia de zonificacion para terreno industrial",
            "Tramite de prescripcion administrativa de edificacion",
            "Solicito permiso para construccion de losa deportiva",
            "Certificado de paramatros urbanisticos para proyecto",
            "Solicito inspeccion tecnica de edificacion concluida",
            "Tramite de subdivision de lote en dos parcelas",
            "Solicito habilitacion de via de acceso peatonal",
            "Constancia de factibilidad de servicios basicos",
            "Solicito levantamiento de observaciones de obra",
            "Tramite de regularizacion de edificacion sin licencia",
            "Solicito autorizacion para anuncio publicitario",
            "Permiso para construccion de jardin en area publica",
            "Solicito certificado de factibilidad para proyecto",
            "Tramite de cambio de uso de suelo de residencial a comercial",
            "Solicito inspeccion final de obra para conformidad",
            "Constancia de area techada y area libre de predio",
            "Solicito licencia para construccion de piscina municipal",
        ],
        'Fiscalizacion': [
            "Denuncio venta informal de bebidas alcoholicas en la plaza",
            "Reporto ruidos molestos de discoteca hasta las 5 am",
            "Fiscalizacion de establecimiento que opera sin licencia",
            "Denuncia por ocupacion indebida de vereda con mercaderia",
            "Reporte de basura acumulada en terreno baldio",
            "Denuncio contaminacion sonora por taller industrial",
            "Fiscalizacion urgente a camal municipal clandestino",
            "Reporto venta de pirotecticos sin autorizacion",
            "Denuncia por alteracion del orden publico en parque",
            "Fiscalizacion de precios en mercado central",
            "Reporte de publicidad electoral sin permiso municipal",
            "Denuncio tala ilegal de arboles en zona urbana",
            "Fiscalizacion de cumplimiento de horario en bares",
            "Reporto construccion ilegal en zona arqueologica",
            "Denuncia por maltrato animal en predio privado",
            "Fiscalizacion de instalaciones de gas en restaurantes",
            "Reporto venta de alimentos en mal estado en la feria",
            "Denuncio invasion de terreno municipal",
            "Fiscalizacion de pesaje en balanzas de mercado",
            "Reporto infraccion de normas contra incendios",
            "Denuncio estacionamiento indebido en zona peatonal",
            "Fiscalizacion a transporte publico informal",
            "Reporto contaminacion de rio por desagues industriales",
            "Denuncio publicidad engañosa en comercio local",
            "Fiscalizacion de licencias en gimnasios del distrito",
        ],
        'Medio Ambiente': [
            "Solicito poda urgente de arboles en la alameda principal",
            "Reporto quema ilegal de basura en zona residencial",
            "Solicito campana de reciclaje para la urbanizacion",
            "Denuncio descarga de desagues industriales al rio",
            "Solicito evaluacion de arbol en riesgo de caida",
            "Reporto derrame de aceite vehicular en via publica",
            "Solicito programa de arborizacion para el distrito",
            "Denuncio extraccion ilegal de agua de subsuelo",
            "Solicito fumigacion contra plagas en parque infantil",
            "Reporto acumulacion de residuos solidos en quebrada",
            "Solicito certificado de evaluacion ambiental para proyecto",
            "Denuncio caza ilegal de aves en area de conservacion",
            "Solicito limpieza de rio ante riesgo de inundacion",
            "Reporto vertimiento de efluentes en cuerpo de agua",
            "Solicito evaluacion de impacto ambiental para obra",
            "Denuncio contaminacion del aire por fabrica ladrillera",
            "Solicito instalacion de contenedores de reciclaje",
            "Reporto tala indiscriminada de arboles en cerro",
            "Solicito mantenimiento de areas verdes del parque",
            "Denuncio mineria ilegal en zona de amortiguamiento",
            "Solicito monitoreo de calidad del aire en la ciudad",
            "Reporto derrame de combustible en estacion de servicio",
            "Solicito certificado de no contaminacion para industria",
            "Denuncio disposicion ilegal de residuos peligrosos",
            "Solicito recuperacion de area degradada por erosion",
        ],
        'Obras Publicas': [
            "Bache profundo en la pista principal del jiron Union",
            "Colapso de red de desague en la urbanizacion los Olivos",
            "Solicito instalacion de luminarias en calle oscura",
            "Reporto rotura de tuberia de agua potable en la esquina",
            "Pista afirmada necesita asfaltado urgente en la avenida",
            "Solicito construccion de veredas peatonales en la zona",
            "Reporto alcantarilla colapsada con mal olor",
            "Solicito mantenimiento de puente peatonal deteriorado",
            "Reporto poste de luz caido en via publica",
            "Solicito instalacion de semaforo en cruce peligroso",
            "Reporto inundacion por lluvias en calle sin drenaje",
            "Solicito construccion de muro de contencion en talud",
            "Reporto hundimiento de calzada en la via principal",
            "Solicito instalacion de barandas de seguridad en puente",
            "Reporto obstruccion de cunetas por sedimentos",
            "Solicito mejoramiento de pista en asentamiento humano",
            "Reporto filtracion de agua en via publica",
            "Solicito construccion de escaleras en ladera",
            "Reporto robo de tapas de alcantarilla en la zona",
            "Solicito canalizacion de aguas pluviales",
            "Reporto deterioro de losa deportiva municipal",
            "Solicito instalacion de reductor de velocidad",
            "Reporto sistema de riego de parque averiado",
            "Solicito construccion de muro de sostenimiento",
            "Reporto fuga de agua potable de la red general",
        ],
        'Registro Civil': [
            "Solicito copia certificada de partida de nacimiento",
            "Tramite de rectificacion de apellido en acta de matrimonio",
            "Inscripcion de nacimiento para menor de edad",
            "Solicito partida de defuncion para tramite de herencia",
            "Tramite de matrimonio civil para proximo mes",
            "Solicito constancia de solteria para tramites en el extranjero",
            "Inscripcion de reconocimiento de hijo menor",
            "Solicito duplicado de partida de matrimonio extraviada",
            "Tramite de divorcio municipal de mutuo acuerdo",
            "Solicito apostilla de partida para uso en el exterior",
            "Inscripcion de defuncion para adulto mayor",
            "Solicito rectificacion de datos en partida de nacimiento",
            "Tramite de separacion de patrimonios",
            "Solicito certificado de inscripcion de matrimonio",
            "Inscripcion de sentencia de divorcio en registro",
            "Solicito partida de nacimiento para obtener pasaporte",
            "Tramite de cambio de nombre propio",
            "Solicito constancia de convivencia para seguro social",
            "Inscripcion de tutela legal para menor de edad",
            "Solicito copia legalizada de partida de defuncion",
            "Tramite de union de hecho notarial",
            "Solicito rectificacion de sexo en partida",
            "Inscripcion de adopcion para menor en abandono",
            "Solicito certificado de inscripcion de partida",
            "Tramite de cancelacion de partida por error",
        ],
        'Rentas': [
            "Solicito exoneracion del pago de arbitrios por ser jubilado",
            "Tramite de fraccionamiento de deuda tributaria",
            "Solicito recibo de impuesto predial para este año",
            "Declaracion de autoevaluo de predio urbano",
            "Solicito beneficio de descuento por pago puntual",
            "Tramite de prescripcion de deuda municipal",
            "Solicito reembolso por pago indebido de arbitrios",
            "Declaracion de transferencia de propiedad",
            "Solicito actualizacion de datos en padron predial",
            "Tramite de exoneracion de impuesto predial por demolicion",
            "Solicito recibo de arbitrios municipales para negocio",
            "Declaracion jurada de terminacion de obra",
            "Solicito fraccionamiento de deuda coactiva",
            "Tramite de variacion de area construida",
            "Solicito descuento por pronto pago de impuesto",
            "Declaracion de inmueble para beneficio tributario",
            "Solicito recibo por alcabala de compraventa",
            "Tramite de reconsideracion de multa tributaria",
            "Solicito actualizacion de valor de predio",
            "Declaracion de predio rustico para exoneracion",
            "Solicito comprobante de no estar en deuda",
            "Tramite de exclusion de predio del padron",
            "Solicito fraccionamiento arbitrios por pandemia",
            "Declaracion de areas comunes para condominio",
            "Solicito certificado de pagos de impuesto predial",
        ],
        'Salud': [
            "Solicito carnet de sanidad para trabajar en restaurante",
            "Tramite de certificado de salud para manipulacion de alimentos",
            "Inspeccion sanitaria urgente en puesto de mercado",
            "Solicito fumigacion contra vectores en vivienda",
            "Campaña de vacunacion para vecinos del distrito",
            "Solicito certificado de discapacidad para tramite municipal",
            "Reporto foco infeccioso por acumulacion de basura",
            "Solicito evaluacion medica para licencia de conducir",
            "Tramite de carnet de sanidad para vendedor ambulante",
            "Solicito desinfeccion de local escolar ante brote",
            "Reporto presencia de roedores en deposito municipal",
            "Solicito certificado de salud ocupacional para trabajador",
            "Campaña de prevencion contra el dengue en el distrito",
            "Solicito inspeccion de condiciones sanitarias en restaurante",
            "Reporto venta informal de medicamentos sin registro",
            "Solicito control sanitario de piscinas municipales",
            "Tramite de certificado de inocuidad para negocio alimenticio",
            "Solicito evaluacion psicologica para tramite de adopcion",
            "Reporto foco de contaminacion en camal municipal",
            "Solicito campaña de esterilizacion de animales callejeros",
            "Tramite de carnet de sanidad para personal de salud",
            "Solicito inspeccion de condiciones higienicas en albergue",
            "Reporto descarga de aguas servidas sin tratamiento",
            "Solicito certificado de salud para deportistas",
            "Campaña de salud preventiva para adultos mayores",
        ]
    }

    prioridad_map = {
        'Comercializacion': ['Baja','Baja','Media','Baja','Media','Baja','Media','Media','Baja','Baja','Baja','Media','Baja','Baja','Media','Baja','Baja','Media','Baja','Media','Media','Baja','Baja','Media','Baja'],
        'Defensa Civil': ['Alta','Alta','Media','Alta','Alta','Alta','Media','Media','Alta','Alta','Alta','Media','Media','Alta','Media','Alta','Media','Alta','Alta','Media','Media','Alta','Alta','Media','Alta'],
        'Desarrollo Urbano': ['Media','Media','Baja','Media','Media','Baja','Baja','Media','Baja','Media','Baja','Baja','Media','Baja','Baja','Baja','Media','Media','Baja','Media','Baja','Media','Media','Baja','Media'],
        'Fiscalizacion': ['Alta','Alta','Alta','Media','Media','Alta','Alta','Alta','Media','Alta','Media','Alta','Media','Alta','Media','Alta','Alta','Alta','Media','Alta','Media','Alta','Alta','Media','Alta'],
        'Medio Ambiente': ['Media','Alta','Media','Alta','Alta','Media','Media','Alta','Media','Alta','Media','Alta','Alta','Alta','Media','Alta','Media','Alta','Media','Alta','Media','Alta','Media','Alta','Media'],
        'Obras Publicas': ['Alta','Alta','Media','Alta','Media','Media','Alta','Media','Alta','Media','Alta','Media','Alta','Media','Media','Media','Alta','Media','Alta','Media','Media','Media','Media','Media','Alta'],
        'Registro Civil': ['Baja','Media','Baja','Media','Media','Baja','Media','Baja','Media','Media','Baja','Media','Media','Baja','Media','Baja','Media','Baja','Media','Baja','Baja','Media','Media','Baja','Media'],
        'Rentas': ['Baja','Media','Baja','Baja','Baja','Media','Baja','Baja','Baja','Media','Baja','Media','Media','Baja','Baja','Baja','Baja','Media','Baja','Baja','Baja','Media','Media','Baja','Baja'],
        'Salud': ['Media','Media','Alta','Alta','Media','Baja','Alta','Baja','Baja','Alta','Alta','Baja','Alta','Alta','Alta','Media','Media','Baja','Alta','Media','Baja','Alta','Alta','Baja','Media'],
    }

    tipos_variacion = [
        " por motivos personales del solicitante",
        " con caracter de urgencia",
        " para tramite documentario completo",
        " para la zona central del distrito",
        " presentado por el vecino de la jurisdiccion",
        " con expediente digital adjunto",
        " para regularizacion de situacion actual",
        " de acuerdo a la ley organica de municipalidades",
        "",
        "",
        "",
        "",
    ]

    textos, areas, prioridades = [], [], []
    for area, textos_area in plantillas.items():
        prios = prioridad_map[area]
        for i, texto in enumerate(textos_area):
            variacion = np.random.choice(tipos_variacion)
            textos.append(texto + variacion)
            areas.append(area)
            prioridades.append(prios[i % len(prios)])

    return pd.DataFrame({'texto_tramite': textos, 'area': areas, 'prioridad': prioridades})


def main():
    print("=" * 65)
    print("  ENTRENAMIENTO DE MODELO DE CLASIFICACION ML")
    print("  Sistema de Gestion Documental Municipal")
    print("=" * 65)

    df = generar_dataset()
    total = len(df)
    print(f"\n{'Dataset generado:':30s} {total} ejemplos de entrenamiento")
    print(f"{'Areas:':30s} {df['area'].nunique()}")
    print(f"{'Prioridades:':30s} {', '.join(sorted(df['prioridad'].unique()))}")
    print(f"\n{'--- Distribucion por Area ---':30s}")
    print(df['area'].value_counts().to_string())
    print(f"\n{'--- Distribucion por Prioridad ---':30s}")
    print(df['prioridad'].value_counts().to_string())

    X = df['texto_tramite']
    y_area = df['area']
    y_prioridad = df['prioridad']

    X_train, X_test, y_area_train, y_area_test, y_prio_train, y_prio_test = train_test_split(
        X, y_area, y_prioridad, test_size=0.20, random_state=42, stratify=y_area
    )

    print(f"\n{'--- Split de datos ---':30s}")
    print(f"{'Entrenamiento:':30s} {len(X_train)} ejemplos")
    print(f"{'Prueba:':30s} {len(X_test)} ejemplos")

    vectorizer = TfidfVectorizer(stop_words=stopwords_es, lowercase=True, max_features=2000)
    X_train_vec = vectorizer.fit_transform(X_train)
    X_test_vec = vectorizer.transform(X_test)

    print(f"\n{'--- Entrenando clasificador de AREA ---':30s}")
    clf_area = RandomForestClassifier(n_estimators=200, random_state=42, max_depth=20)
    clf_area.fit(X_train_vec, y_area_train)
    y_area_pred = clf_area.predict(X_test_vec)
    area_accuracy = accuracy_score(y_area_test, y_area_pred)
    print(f"\nAccuracy AREA: {area_accuracy:.4f} ({area_accuracy*100:.2f}%)")
    print(f"\nClassification Report AREA:")
    print(classification_report(y_area_test, y_area_pred))
    print(f"Confusion Matrix AREA:")
    print(confusion_matrix(y_area_test, y_area_pred))

    print(f"\n{'--- Entrenando clasificador de PRIORIDAD ---':30s}")
    clf_prio = RandomForestClassifier(n_estimators=200, random_state=42, max_depth=15)
    clf_prio.fit(X_train_vec, y_prio_train)
    y_prio_pred = clf_prio.predict(X_test_vec)
    prio_accuracy = accuracy_score(y_prio_test, y_prio_pred)
    print(f"\nAccuracy PRIORIDAD: {prio_accuracy:.4f} ({prio_accuracy*100:.2f}%)")
    print(f"\nClassification Report PRIORIDAD:")
    print(classification_report(y_prio_test, y_prio_pred))
    print(f"Confusion Matrix PRIORIDAD:")
    print(confusion_matrix(y_prio_test, y_prio_pred))

    print(f"\n{'--- Guardando modelos en /models/ ---':30s}")
    joblib.dump(vectorizer, os.path.join(MODELS_DIR, 'vectorizador_tfidf.pkl'))
    joblib.dump(clf_area, os.path.join(MODELS_DIR, 'modelo_area_municipal.pkl'))
    joblib.dump(clf_prio, os.path.join(MODELS_DIR, 'modelo_prioridad_municipal.pkl'))

    metricas = {
        'total_ejemplos': total,
        'train_size': len(X_train),
        'test_size': len(X_test),
        'accuracy_area': round(float(area_accuracy), 4),
        'accuracy_prioridad': round(float(prio_accuracy), 4),
        'features': vectorizer.max_features,
        'distribucion_area': df['area'].value_counts().to_dict(),
        'distribucion_prioridad': df['prioridad'].value_counts().to_dict()
    }
    with open(os.path.join(MODELS_DIR, 'metricas_modelo.json'), 'w', encoding='utf-8') as f:
        json.dump(metricas, f, indent=2, ensure_ascii=False)

    print(f"\n{'Modelos guardados exitosamente:':30s}")
    print(f"  - {MODELS_DIR}\\vectorizador_tfidf.pkl")
    print(f"  - {MODELS_DIR}\\modelo_area_municipal.pkl")
    print(f"  - {MODELS_DIR}\\modelo_prioridad_municipal.pkl")
    print(f"  - {MODELS_DIR}\\metricas_modelo.json")
    print(f"\n{'RESUMEN DE METRICAS':30s}")
    print(f"{'Accuracy Area:':30s} {area_accuracy*100:.2f}%")
    print(f"{'Accuracy Prioridad:':30s} {prio_accuracy*100:.2f}%")
    print(f"{'Total ejemplos:':30s} {total}")
    print(f"{'Train/Test split:':30s} {len(X_train)}/{len(X_test)} ({int(len(X_test)/total*100)}%)")
    print("=" * 65)
    print("  ENTRENAMIENTO COMPLETADO EXITOSAMENTE")
    print("=" * 65)


if __name__ == '__main__':
    main()
