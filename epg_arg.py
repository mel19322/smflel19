import gzip
import re
import time
import unicodedata
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import datetime, timedelta, timezone
import requests

BASE_URL = "https://contentapi-ar.cdn.telefonica.com/29/default/es-AR"
TZ_AR = timezone(timedelta(hours=-3))

MAPA_PRINCIPAL = "100"
DIAS_A_DESCARGAR = 3
LOTE_CANALES = 5
LIMITE_PAGINA = 1000
MAX_PAGINAS = 5
TIMEOUT = (10, 20)
REINTENTOS = 2
INCLUIR_CANAL_TEST = False

GENERAR_ALIAS = True

ARCHIVO_XML = "arg.xml"
ARCHIVO_GZ = "arg.xml.gz"

HEADERS = {
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "es-AR,es;q=0.9",
    "Origin": "https://tv.movistar.com.ar",
    "Referer": "https://tv.movistar.com.ar/tv-guide/epg",
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/130.0.0.0 Safari/537.36"
    ),
}

# El primer elemento es el principal; los adicionales (si hay) solo se emiten si GENERAR_ALIAS = True.
MAPEO_CANALES = {
    "LCH4049": [("MovistarEventos.ar", "Movistar Eventos.ar")],
    "LCH3339": [("America.ar", "America.ar"), ("AMERICA2.ar", "AMERICA 2.ar")],
    "LCH3075": [("TVPublica.ar", "TVPublica.ar")],
    "LCH3077": [("ElNueve.ar", "El Nueve.ar"), ("Canal9.ar", "Canal 9.ar")],
    "LCH3346": [("Telefe.ar", "Telefe.ar")],
    "LCH3337": [("ElTrece.ar", "El Trece.ar"), ("Canal13.ar", "Canal 13.ar")],
    "LCH3983": [("NetTV.ar", "Net TV.ar")],
    "LCH4000": [("Canal8MardelPlata.ar", "Canal 8 Mar del Plata.ar")],
    "LCH3982": [("Canal10MardelPlata.ar", "Canal 10 Mar del Plata.ar")],
    "LCH3996": [("Canal7BahiaBlanca.ar", "Canal 7 Bahia Blanca.ar")],
    "LCH3999": [("TelefeBahiaBlanca.ar", "Telefe Bahia Blanca.ar")],
    "LCH3997": [("ElSeisTV.ar", "El Seis Tv.ar")],
    "LCH4001": [("TelefeNeuquen.ar", "Telefe Neuquen.ar")],
    "LCH3994": [("Canal10RioNegro.ar", "Canal 10 Rio Negro.ar")],
    "LCH3979": [("Canal9Televida.ar", "Canal 9 Televida.ar")],
    "LCH3338": [("TN.ar", "TN.ar")],
    "LCH3267": [("LaNacion+.ar", "La Nacion+.ar")],
    "LCH3340": [("C5N.ar", "C5N.ar")],
    "LCH6358": [("Canal26.ar", "Canal 26.ar")],
    "LCH3079": [("CronicaTV.ar", "Cronica Tv.ar")],
    "LCH3805": [("A24.ar", "A24.ar")],
    "LCH6601": [("CanaldelaCiudad.ar", "Canal de la Ciudad.ar")],
    "LCH3175": [("Espn.ar", "Espn.ar")],
    "LCH3125": [("Espn2.ar", "Espn 2.ar")],
    "LCH3124": [("Espn3.ar", "Espn 3.ar")],
    "LCH3179": [("Espn4.ar", "Espn 4.ar")],
    "LCH3280": [("FoxSports.ar", "Fox Sports.ar")],
    "LCH3320": [("FoxSports2.ar", "Fox Sports 2.ar")],
    "LCH3308": [("FoxSports3.ar", "Fox Sports 3.ar")],
    "LCH3356": [("TyCSports.ar", "TyC Sports.ar")],
    "LCH7247": [("TyCSports2.ar", "TyC Sports 2.ar")],
    "LCH3266": [("ElGarage.ar", "El Garage.ar")],
    "LCH3899": [("DeporTv.ar", "DeporTv.ar")],
    "LCH3895": [("DiscoveryTurbo.ar", "Discovery Turbo.ar")],
    "LCH6240": [("PXSports.ar", "PX Sports.ar")],
    "LCH3349": [("TNTSportsPremium.ar", "TNT Sports Premium.ar"), ("TNTSports.ar", "TNT Sports.ar")],
    "LCH3281": [("EspnPremium.ar", "Espn Premium.ar"), ("FOXSportsPremium.ar", "FOX Sports Premium.ar")],
    "LCH3123": [("Cinemax.ar", "Cinemax.ar")],
    "LCH3269": [("Cinecanal.ar", "Cinecanal.ar")],
    "LCH3268": [("StarChannel.ar", "Star Channel.ar")],
    "LCH3351": [("TNT.ar", "TNT.ar")],
    "LCH3804": [("CINE.ar", "CineAr.ar")],
    "LCH3317": [("Space.ar", "Space.ar")],
    "LCH3348": [("TCM.ar", "TCM.ar")],
    "LCH3358": [("USANETWORK.ar", "USA.ar")],
    "LCH3891": [("EuropaEuropa.ar", "Europa Europa.ar")],
    "LCH3440": [("DHE.ar", "DHE.ar")],
    "LCH3869": [("Volver.ar", "Volver.ar")],
    "LCH3984": [("StudioUniversal.ar", "Studio Universal.ar")],
    "LCH3173": [("Warner.ar", "Warner.ar")],
    "LCH6603": [("AdultSwim.ar", "Adult Swim.ar")],
    "LCH3178": [("SonyChannel.ar", "Sony Channel.ar")],
    "LCH3802": [("UniversalTV.ar", "Universal TV.ar")],
    "LCH3321": [("FX.ar", "FX.ar")],
    "LCH3887": [("Amc.ar", "Amc.ar")],
    "LCH3352": [("TNTSeries.ar", "TNT Series.ar")],
    "LCH3177": [("AXN.ar", "AXN.ar")],
    "LCH3900": [("Atreseries.ar", "Atreseries.ar")],
    "LCH3078": [("Antena3.ar", "Antena 3.ar")],
    "LCH3318": [("TNTNovelas.ar", "TNT Novelas.ar")],
    "LCH3310": [("ComedyCentral.ar", "Comedy Central.ar")],
    "LCH3896": [("DISCOVERYID.ar", "Investigation Discovery.ar")],
    "LCH3993": [("Telemundo.ar", "Telemundo.ar")],
    "LCH3122": [("AandE.ar", "AandE.ar")],
    "LCH3119": [("HBO.ar", "HBO.ar")],
    "LCH3117": [("HBO2.ar", "HBO 2.ar")],
    "LCH3118": [("HBOFamily.ar", "HBO Family.ar")],
    "LCH3121": [("HBOPlus.ar", "HBO Plus.ar")],
    "LCH3127": [("HBOSignature.ar", "HBO Signature.ar")],
    "LCH3128": [("HBOMundi.ar", "HBO Mundi.ar")],
    "LCH3120": [("HBOXtreme.ar", "HBO Xtreme.ar")],
    "LCH3129": [("HBOPop.ar", "HBO Pop.ar")],
    "LCH3328": [("DisneyChannel.ar", "Disney Channel.ar")],
    "LCH3329": [("DisneyJunior.ar", "Disney Junior.ar")],
    "LCH3363": [("DiscoveryKids.ar", "Discovery Kids.ar")],
    "LCH7075": [("PlimPlim.ar", "Plim Plim.ar")],
    "LCH3270": [("BabyTv.ar", "Baby Tv.ar")],
    "LCH3353": [("Cartoonito.ar", "Cartoonito.ar")],
    "LCH3305": [("CartoonNetwork.ar", "Cartoon Network.ar")],
    "LCH3306": [("Nickelodeon.ar", "Nickelodeon.ar")],
    "LCH3304": [("NickJr.ar", "NickJr.ar")],
    "LCH3071": [("PakaPaka.ar", "PakaPaka.ar")],
    "LCH3990": [("Tooncast.ar", "Tooncast.ar")],
    "LCH5662": [("Clan.ar", "Clan.ar")],
    "LCH3364": [("Discovery.ar", "Discovery.ar")],
    "LCH3950": [("HGTV.ar", "HGTV.ar")],
    "LCH3980": [("DiscoveryScience.ar", "Discovery Science.ar")],
    "LCH3988": [("DiscoveryTheater.ar", "Discovery Theater.ar")],
    "LCH3978": [("DiscoveryWorld.ar", "Discovery World.ar")],
    "LCH3322": [("NATGEO.ar", "National Geographic.ar")],
    "LCH3893": [("AnimalPlanet.ar", "Animal Planet.ar")],
    "LCH3070": [("Encuentro.ar", "Encuentro.ar")],
    "LCH3176": [("History.ar", "History.ar")],
    "LCH3126": [("History2.ar", "History 2.ar"), ("H2.ar", "H2.ar")],
    "LCH3890": [("FilmAndArts.ar", "FilmAndArts.ar")],
    "LCH3894": [("DiscoveryHomeAndHealth.ar", "DiscoveryHomeAndHealth.ar")],
    "LCH3897": [("TLC.ar", "TLC.ar")],
    "LCH3312": [("ElGourmet.ar", "El Gourmet.ar")],
    "LCH3172": [("Lifetime.ar", "Lifetime.ar")],
    "LCH3342": [("FoodNetwork.ar", "Food Network.ar")],
    "LCH3991": [("HolaTV.ar", "Hola TV.ar")],
    "LCH3361": [("CanalA.ar", "Canal A.ar")],
    "LCH3282": [("E!Entertainment.ar", "E! Entertainment.ar")],
    "LCH3369": [("CiudadMagazine.ar", "Ciudad Magazine.ar")],
    "LCH6935": [("Daystar.ar", "Daystar.ar")],
    "LCH7072": [("CanalRural.ar", "Canal Rural.ar")],
    "LCH3303": [("MTV.ar", "MTV.ar")],
    "LCH3350": [("HTV.ar", "HTV.ar")],
    "LCH3265": [("CanaldelaMusica.ar", "Canal de la Musica.ar"), ("ElCanalDeLaMusica.ar", "El Canal de la Música.ar")],
    "LCH3868": [("Quiero.ar", "Quiero.ar")],
    "LCH3347": [("CnnenEspañol.ar", "Cnn en Español.ar")],
    "LCH3989": [("CNN.ar", "CNN.ar")],
    "LCH3076": [("BbcWorldNews.ar", "Bbc World News.ar")],
    "LCH3341": [("TVE.ar", "TVE.ar")],
    "LCH3987": [("RAI.ar", "Rai Italia.ar"), ("CanalRAIInternational.ar", "Canal RAI International.ar")],
    "LCH3998": [("France24enEspañol.ar", "France 24 en Español.ar")],
    "LCH6467": [("Argentina12.ar", "Argentina 12.ar")],
    "LCH7304": [("KZO.ar", "KZO.ar")],
    "LCH7307": [("MixTV.ar", "Mix TV.ar")],
    "LCH7150": [("DSports.ar", "DSports.ar")],
    "LCH7151": [("DSports2.ar", "DSports 2.ar")],
    "LCH3888": [("AMCSeries.ar", "AMC Series.ar")],
    "LCH4004": [("AmericaTVInterior.ar", "America TV Interior.ar")],
    "LCH4003": [("Canal9Interior.ar", "Canal 9 Interior.ar")],
    "LCH4005": [("TelefeInterior.ar", "Telefe Interior.ar")],
    "LCH4006": [("ElTreceInterior.ar", "El Trece Interior.ar")],
}


def formatear_fecha_utc(ts_segundos):
    """Convierte timestamp Unix (segundos) a formato XMLTV UTC (+0000) igual a argentina.xml."""
    dt = datetime.fromtimestamp(int(ts_segundos), tz=timezone.utc)
    return dt.strftime("%Y%m%d%H%M%S +0000")


def primera_url_imagen(images_dict, claves):
    if not isinstance(images_dict, dict):
        return None
    for clave in claves:
        items = images_dict.get(clave) or []
        if isinstance(items, list) and items:
            url = items[0].get("Url")
            if isinstance(url, str) and url.startswith("http"):
                return url
    return None


def canal_en_mapa(canal, mapa_objetivo):
    mapas = (canal.get("Attributes") or {}).get("ca_channelmaps") or []
    return "null" in mapas or mapa_objetivo in mapas


def resolver_identidades(canal):
    """Devuelve lista de (id, display_name) para un canal de Movistar."""
    pid = canal.get("Pid")
    if pid in MAPEO_CANALES:
        lista = MAPEO_CANALES[pid]
        return lista if GENERAR_ALIAS else [lista[0]]

    # Fallback automático para cualquier canal nuevo que agregue Movistar
    nombre = (canal.get("CallLetter") or canal.get("Name") or canal.get("Title") or pid).strip()
    sin_tildes = "".join(
        c for c in unicodedata.normalize("NFKD", nombre) if not unicodedata.combining(c)
    )
    id_limpio = re.sub(r"[^A-Za-z0-9+!/]+", "", sin_tildes) or pid
    return [(f"{id_limpio}.ar", f"{nombre}.ar")]


def get_con_reintentos(session, url, params):
    ultimo_error = None
    for intento in range(1, REINTENTOS + 2):
        try:
            r = session.get(url, params=params, timeout=TIMEOUT)
            r.raise_for_status()
            return r.json()
        except requests.RequestException as e:
            ultimo_error = e
            if intento <= REINTENTOS:
                time.sleep(1.5 * intento)
    raise ultimo_error


def obtener_canales(session):
    canales = []
    offset = 0
    while True:
        params = {
            "ca_deviceTypes": "401",
            "contentTypes": "LCH",
            "ca_active": "true",
            "ca_requiresPin": "false",
            "includeAttributes": "ca_channelmaps,ca_channelmapnumber",
            "fields": "Pid,Name,Title,ChannelNumber,CallLetter,images.logo,images.icon",
            "orderBy": "contentOrder",
            "offset": offset,
            "limit": LIMITE_PAGINA,
        }
        data = get_con_reintentos(session, f"{BASE_URL}/contents/all", params)
        lote = (data.get("Content") or {}).get("List") or []
        canales.extend(lote)
        if len(lote) < LIMITE_PAGINA:
            break
        offset += LIMITE_PAGINA

    filtrados = []
    for c in canales:
        if not INCLUIR_CANAL_TEST and c.get("CallLetter") == "TEST":
            continue
        if canal_en_mapa(c, MAPA_PRINCIPAL):
            filtrados.append(c)
    return filtrados


def obtener_programacion(session, pids, inicio_s, fin_s):
    programas = []
    pids_vistos = set()
    offset = 0

    for _ in range(MAX_PAGINAS):
        params = {
            "ca_deviceTypes": "null|401",
            "ca_channelmaps": f"{MAPA_PRINCIPAL}|null",
            "fields": "Pid,Title,Description,Start,End,LiveChannelPid",
            "orderBy": "START_TIME:a",
            "filteravailability": "false",
            "starttime": inicio_s,
            "endtime": fin_s,
            "livechannelpids": ",".join(p.lower() for p in pids),
            "offset": offset,
            "limit": LIMITE_PAGINA,
        }
        data = get_con_reintentos(session, f"{BASE_URL}/schedules", params)
        lote = data.get("Content") or []
        if not isinstance(lote, list) or not lote:
            break

        nuevos = 0
        for p in lote:
            p_pid = p.get("Pid")
            if p_pid and p_pid in pids_vistos:
                continue
            if p_pid:
                pids_vistos.add(p_pid)
            programas.append(p)
            nuevos += 1

        if len(lote) < LIMITE_PAGINA or nuevos == 0:
            break
        offset += LIMITE_PAGINA

    return programas


def linea_canal(ch_id, display_name, logo_url):
    ch_el = ET.Element("channel", {"id": ch_id})
    ET.SubElement(ch_el, "display-name").text = display_name
    if logo_url:
        ET.SubElement(ch_el, "icon", {"src": logo_url})
    return ET.tostring(ch_el, encoding="unicode")


def linea_programa(ch_id, start_s, end_s, titulo, desc):
    prog_el = ET.Element(
        "programme",
        {
            "start": formatear_fecha_utc(start_s),
            "stop": formatear_fecha_utc(end_s),
            "channel": ch_id,
        },
    )
    ET.SubElement(prog_el, "title").text = titulo
    if desc:
        ET.SubElement(prog_el, "desc").text = desc
    return ET.tostring(prog_el, encoding="unicode")


def generar_epg():
    session = requests.Session()
    session.headers.update(HEADERS)

    canales = obtener_canales(session)
    print(f"Canales obtenidos de Movistar: {len(canales)}", flush=True)
    if not canales:
        return

    pids_validos = []
    # ch_id -> (display_name, logo_url)
    canales_xml = {}
    # pid_movistar -> [ch_id, ...]
    pid_a_ids = {}

    for c in canales:
        pid = c.get("Pid")
        if not pid:
            continue
        pids_validos.append(pid)
        logo = primera_url_imagen(c.get("Images"), ("Icon", "Logo"))
        identidades = resolver_identidades(c)
        pid_a_ids[pid] = []
        for ch_id, display_name in identidades:
            if ch_id not in canales_xml:
                canales_xml[ch_id] = (display_name, logo)
            pid_a_ids[pid].append(ch_id)

    medianoche_hoy = datetime.now(TZ_AR).replace(hour=0, minute=0, second=0, microsecond=0)
    total_lotes = (len(pids_validos) + LOTE_CANALES - 1) // LOTE_CANALES

    # ch_id -> {(start, end): (titulo, desc)}
    programas_por_canal = defaultdict(dict)

    for dia in range(DIAS_A_DESCARGAR):
        inicio_dt = medianoche_hoy + timedelta(days=dia)
        fin_dt = inicio_dt + timedelta(days=1)
        inicio_s = int(inicio_dt.timestamp())
        fin_s = int(fin_dt.timestamp())
        fecha_str = inicio_dt.strftime("%Y-%m-%d")
        print(f"\nDescargando {fecha_str} ({total_lotes} lotes)...", flush=True)

        for idx in range(0, len(pids_validos), LOTE_CANALES):
            num_lote = idx // LOTE_CANALES + 1
            lote = pids_validos[idx : idx + LOTE_CANALES]
            t0 = time.monotonic()

            try:
                programas = obtener_programacion(session, lote, inicio_s, fin_s)
            except requests.RequestException as e:
                print(f"  [{fecha_str}] Lote {num_lote}/{total_lotes} ERROR: {e}", flush=True)
                continue

            agregados = 0
            for p in programas:
                ch_pid = p.get("LiveChannelPid")
                start = p.get("Start")
                end = p.get("End")
                if not (ch_pid and start is not None and end is not None):
                    continue
                ids_destino = pid_a_ids.get(ch_pid)
                if not ids_destino:
                    continue

                clave_tiempo = (int(start), int(end))
                titulo = (p.get("Title") or "Sin título").strip()
                desc = (p.get("Description") or "").strip()

                for ch_id in ids_destino:
                    if clave_tiempo not in programas_por_canal[ch_id]:
                        programas_por_canal[ch_id][clave_tiempo] = (titulo, desc)
                agregados += 1

            dt_seg = time.monotonic() - t0
            print(
                f"  [{fecha_str}] Lote {num_lote}/{total_lotes}: "
                f"{agregados} programas ({dt_seg:.1f}s)",
                flush=True,
            )
            time.sleep(0.15)

    
    ids_ordenados = sorted(canales_xml.keys(), key=lambda x: x.lower())

    lineas = [
        '<?xml version="1.0" encoding="UTF-8" ?>',
        '<tv generator-info-name="ARG-EPG">',
    ]

    for ch_id in ids_ordenados:
        display_name, logo = canales_xml[ch_id]
        lineas.append(linea_canal(ch_id, display_name, logo))

    total_programas = 0
    for ch_id in ids_ordenados:
        progs = programas_por_canal.get(ch_id)
        if not progs:
            continue
        for (start_s, end_s), (titulo, desc) in sorted(progs.items()):
            lineas.append(linea_programa(ch_id, start_s, end_s, titulo, desc))
            total_programas += 1

    lineas.append("</tv>\n")
    contenido_bytes = "\n".join(lineas).encode("utf-8")

    # Guardar XML sin comprimir
    with open(ARCHIVO_XML, "wb") as f:
        f.write(contenido_bytes)

    # Guardar XML.GZ con nombre interno "arg.xml"
    with open(ARCHIVO_GZ, "wb") as raw_f:
        with gzip.GzipFile(filename=ARCHIVO_XML, mode="wb", fileobj=raw_f) as gz_f:
            gz_f.write(contenido_bytes)

    print(
        f"\nListo: {ARCHIVO_XML} y {ARCHIVO_GZ} "
        f"({len(ids_ordenados)} canales, {total_programas} programas)",
        flush=True,
    )


if __name__ == "__main__":
    generar_epg()
