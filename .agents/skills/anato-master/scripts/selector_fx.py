"""Conservative editorial effect suggestions; never apply or approve a scene."""
import re
import unicodedata

VERSION = '1'
INTENTIONS = {'anatomia','orientacion','movimiento','comparacion','clinica'}


def words(text):
    text = ''.join(c for c in unicodedata.normalize('NFD', text.casefold()) if unicodedata.category(c) != 'Mn')
    return set(re.findall(r'[^\W_]+', text))


def recommend(text, intention):
    if not isinstance(text,str) or not text.strip() or intention not in INTENTIONS:
        raise ValueError('fragmento/intencion invalida')
    t=words(text); items=[]
    def add(effect, reason, needs, presets=()):
        items.append(dict(efecto=effect,motivo=reason,requisitos=list(needs),presets=list(presets),estado='POR_REVISAR'))
    negation=bool(t & {'no','sin','nunca','tampoco','ausencia','impide','impiden','bloquea','bloquean'})
    if intention=='clinica':
        add('secuencia_clinica','Orientar el caso antes de focalizar el mecanismo',('contexto clinico comprobado','recursos con derechos','distinguir anatomia normal y patologia'))
    if intention=='comparacion':
        add('comparacion_estable','Mantener escala y orientacion comparables',('vistas homologas verificadas','espacio y lectura suficientes'))
    vascular=bool(t & {'sangre','sanguineo','sanguinea','vascular','arteria','arterias','vena','venas'})
    neural=bool(t & {'nervio','nervios','nerviosa','nervioso','neurona','neuronas'})
    flow=bool(t & {'circula','circulan','circulacion','fluye','fluyen','flujo','transporta','transportan','irrigacion'})
    impulse=bool(t & {'impulso','impulsos','conduccion','propaga','propagan','transmite','transmiten'})
    movement=bool(t & {'flexion','extension','rotacion','gira','giran','flexiona','extiende','desplaza','desplazan'})
    if not negation and ((vascular and flow) or (neural and impulse)):
        add('trayectoria_animada','El fragmento menciona transporte vascular o conduccion nerviosa',('ruta y sentido verificados','velocidad ilustrativa explicita','evitar interpretar particulas como medicion fisiologica'),('flujo_ilustrativo',))
    if not negation and movement and intention in {'movimiento','clinica'}:
        add('movimiento_independiente','El fragmento describe un movimiento',('segmentos separados','pivote y recorrido verificados','anclas moviles revisadas'))
    if len(items)<3:
        add('focalizacion','Orientar y destacar solo lo relevante',('recurso adecuado','region y anclas verificadas','contraste del perfil'),('foco_suave','conector_protagonista','rotulo_narrado'))
    return dict(version=VERSION,estado='PROPUESTA_NO_APROBADA',efectos=items[:3],
                aviso='Heuristica lexical; no interpreta negaciones por alcance, no aplica efectos ni genera tiempos, rutas, recursos o aprobaciones. Revisar guion y contexto.')
