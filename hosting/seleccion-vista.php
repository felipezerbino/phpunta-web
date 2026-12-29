<?php
// Vista previa del link de una SELECCIÓN de la central de reservas (lo que muestra WhatsApp al pegar el link).
// Solo la reciben los robots de vista previa: el .htaccess de la raíz los manda acá cuando piden /reservas/?sel=ID
// (o /pt/reservas/, /en/reservas/). Las personas siguen yendo a la página de siempre.
// Se sube A MANO por el Administrador de archivos a public_html/phpunta.uy/reservas/ (el deployer no acepta .php).
// Los datos salen de /web/seleccion/vista del backend (título, nota, fechas y una foto; no cuenta como visita).
header('Content-Type: text/html; charset=utf-8');
$id = isset($_GET['id']) ? (string)$_GET['id'] : '';
if (!preg_match('/^[A-Za-z0-9_-]{12,16}$/', $id)) { http_response_code(404); echo 'No encontrada'; exit; }
$lang = (isset($_GET['lang']) && preg_match('/^(pt|en)\b/', (string)$_GET['lang'], $m)) ? $m[1] : 'es';
$url = 'https://phpunta.uy' . ($lang === 'es' ? '/reservas/' : '/' . $lang . '/reservas/') . '?sel=' . $id;

$raw = false;
$api = 'https://phpunta-backend-production.up.railway.app/web/seleccion/vista?id=' . rawurlencode($id);
if (function_exists('curl_init')) {
  $c = curl_init($api);
  curl_setopt_array($c, array(CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 5, CURLOPT_CONNECTTIMEOUT => 3, CURLOPT_HTTPHEADER => array('Accept: application/json')));
  $raw = curl_exec($c);
  if (curl_getinfo($c, CURLINFO_HTTP_CODE) !== 200) $raw = false;
  curl_close($c);
}
if ($raw === false && ini_get('allow_url_fopen')) {
  $raw = @file_get_contents($api, false, stream_context_create(array('http' => array('timeout' => 5))));
}
$d = $raw ? json_decode($raw, true) : null;
if (!is_array($d) || empty($d['ok'])) $d = array();

$T = array(
  'es' => array('tit' => 'Opciones para tu estadía en Punta del Este', 'sel' => 'Selección personalizada de Premium Host Punta',
    'desc' => 'Elegimos estas propiedades para vos. Precios finales con la limpieza incluida y sin comisiones de plataformas.',
    'del' => 'Del', 'al' => 'al', 'de' => 'de', 'noche' => 'noche', 'noches' => 'noches', 'pers' => 'personas', 'prop' => 'propiedades', 'prop1' => 'propiedad',
    'meses' => array('enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre'), 'ir' => 'Ver la selección'),
  'pt' => array('tit' => 'Opções para a sua estadia em Punta del Este', 'sel' => 'Seleção personalizada da Premium Host Punta',
    'desc' => 'Escolhemos estes imóveis para você. Preços finais com a limpeza incluída e sem comissões de plataformas.',
    'del' => 'De', 'al' => 'a', 'de' => 'de', 'noche' => 'noite', 'noches' => 'noites', 'pers' => 'pessoas', 'prop' => 'imóveis', 'prop1' => 'imóvel',
    'meses' => array('janeiro','fevereiro','março','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro'), 'ir' => 'Ver a seleção'),
  'en' => array('tit' => 'Options for your stay in Punta del Este', 'sel' => 'A personalized selection by Premium Host Punta',
    'desc' => 'We picked these properties for you. Final prices with cleaning included and no platform fees.',
    'del' => 'From', 'al' => 'to', 'de' => '', 'noche' => 'night', 'noches' => 'nights', 'pers' => 'guests', 'prop' => 'properties', 'prop1' => 'property',
    'meses' => array('January','February','March','April','May','June','July','August','September','October','November','December'), 'ir' => 'See the selection'),
);
$t = $T[$lang];
$fecha = function ($iso) use ($t, $lang) {
  $p = explode('-', $iso); if (count($p) !== 3) return '';
  $mes = $t['meses'][(int)$p[1] - 1];
  return $lang === 'en' ? $mes . ' ' . (int)$p[2] : (int)$p[2] . ' ' . $t['de'] . ' ' . $mes;
};
$partes = array();
if (!empty($d['desde']) && !empty($d['hasta'])) {
  $n = (int)round((strtotime($d['hasta'] . ' 00:00:00 UTC') - strtotime($d['desde'] . ' 00:00:00 UTC')) / 86400);
  $partes[] = $t['del'] . ' ' . $fecha($d['desde']) . ' ' . $t['al'] . ' ' . $fecha($d['hasta']) . ' · ' . $n . ' ' . ($n === 1 ? $t['noche'] : $t['noches']);
  if (!empty($d['huespedes'])) $partes[] = (int)$d['huespedes'] . ' ' . $t['pers'];
}
if (!empty($d['propiedades'])) $partes[] = (int)$d['propiedades'] . ' ' . ((int)$d['propiedades'] === 1 ? $t['prop1'] : $t['prop']);
$titulo = !empty($d['titulo']) ? $d['titulo'] : $t['tit'];
$desc = (count($partes) ? implode(' · ', $partes) . '. ' : '') . (!empty($d['nota']) ? $d['nota'] : $t['desc']);
if (function_exists('mb_substr') && mb_strlen($desc, 'UTF-8') > 300) $desc = rtrim(mb_substr($desc, 0, 297, 'UTF-8')) . '…';
$img = (!empty($d['foto']) && preg_match('#^https://#', $d['foto'])) ? $d['foto'] : 'https://phpunta.uy/assets/img/og-image.jpg?v=3';
$e = function ($s) { return htmlspecialchars((string)$s, ENT_QUOTES, 'UTF-8'); };
?><!doctype html>
<html lang="<?php echo $e($lang); ?>"><head>
<meta charset="utf-8">
<meta name="robots" content="noindex">
<title><?php echo $e($titulo); ?> | Premium Host Punta</title>
<meta name="description" content="<?php echo $e($desc); ?>">
<meta property="og:type" content="website">
<meta property="og:site_name" content="<?php echo $e($t['sel']); ?>">
<meta property="og:title" content="<?php echo $e($titulo); ?>">
<meta property="og:description" content="<?php echo $e($desc); ?>">
<meta property="og:url" content="<?php echo $e($url); ?>">
<meta property="og:image" content="<?php echo $e($img); ?>">
<meta name="twitter:card" content="summary_large_image">
<meta http-equiv="refresh" content="0;url=<?php echo $e($url); ?>">
</head><body><p><a href="<?php echo $e($url); ?>"><?php echo $e($t['ir']); ?></a></p></body></html>
