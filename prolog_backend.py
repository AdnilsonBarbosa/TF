import os

# O pyswip precisa de encontrar a DLL do SWI-Prolog; garantimos que o
# diretório de instalação está no PATH antes de o importar.
_SWIPL_BIN_CANDIDATOS = [
    r"C:\Program Files\swipl\bin",
    r"C:\Program Files (x86)\swipl\bin",
]
for _bin_dir in _SWIPL_BIN_CANDIDATOS:
    if os.path.isdir(_bin_dir) and _bin_dir not in os.environ["PATH"]:
        os.environ["PATH"] = _bin_dir + os.pathsep + os.environ["PATH"]

from pyswip import Prolog

_KB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plastcv.pl")

_prolog = Prolog()
_prolog.consult(_KB_PATH)

# O Prolog devolve apenas o código (ASCII); o texto em português é
# resolvido aqui, porque caracteres acentuados ficam corrompidos ao
# atravessar o pyswip no Windows.
_TEXTO_DESTINO = {
    'reciclagem_plasticos': 'Enviar para usina de reciclagem de plásticos',
    'fundicao_aluminio': 'Enviar para fundição de alumínio',
    'triagem_manual': 'Triagem manual necessária',
}


def pode_reciclar(material):
    """Consulta o Prolog: este material é reciclável?"""
    return bool(list(_prolog.query(f"pode_reciclar('{material}')")))


def destino_recomendado(material):
    """Consulta o Prolog: qual o destino recomendado para este material?"""
    resultados = list(_prolog.query(f"destino_recomendado('{material}', Destino)"))
    if resultados:
        codigo = str(resultados[0]["Destino"])
        return _TEXTO_DESTINO.get(codigo, 'Triagem manual necessária')
    return 'Triagem manual necessária'


def calcular_impacto(peso_kg, tipo_material):
    """Consulta o Prolog para calcular o impacto ambiental da reciclagem."""
    query = f"impacto_ambiental('{tipo_material}', {peso_kg}, CO2, Agua, Energia, Petroleo)"
    resultados = list(_prolog.query(query))

    if resultados:
        r = resultados[0]
        return {
            'co2_evitado': float(r['CO2']),
            'agua_economizada': float(r['Agua']),
            'energia_economizada': float(r['Energia']),
            'petroleo_nao_usado': float(r['Petroleo']),
        }

    return {'co2_evitado': 0.0, 'agua_economizada': 0.0, 'energia_economizada': 0.0, 'petroleo_nao_usado': 0.0}
