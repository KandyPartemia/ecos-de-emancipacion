import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';

// Topic boundaries checked against the current textbook index, pp. 9-13.
let topics = {
  14: [16, 'Construcción de polígonos regulares'],
  22: [26, 'Propiedades de los exponentes para la resolución de operaciones algebraicas'],
  27: [32, 'Desigualdades con expresiones algebraicas'],
  33: [40, 'Sistemas de dos ecuaciones lineales con dos incógnitas'],
  41: [46, 'La proporcionalidad inversa de dos magnitudes o cantidades y su representación'],
  47: [51, 'Construcción a escala de triángulos, cuadriláteros y polígonos regulares o irregulares'],
  62: [68, 'Múltiplos y submúltiplos de sistemas de medidas'],
  69: [79, 'Perímetro y área de figuras compuestas'],
  80: [84, 'Recolección, registro, análisis y comunicación de datos'],
  98: [102, 'Experimentos aleatorios y registro de los resultados'],
  103: [105, 'Medición de probabilidad, su equivalencia y representación'],
  106: [111, 'Sucesiones cuadráticas'],
  115: [120, 'Aplicaciones de la hidrostática'],
  121: [125, 'Cambio climático'],
  126: [131, 'Cinemática'],
  152: [161, 'Desarrollo científico y tecnológico'],
  162: [168, 'Dinámica del Sistema Solar'],
  177: [181, 'Energía solar'],
  190: [194, 'Equilibrio'],
  195: [197, 'Equilibrio térmico'],
  198: [203, 'Estructura de la materia'],
  208: [221, 'Fuentes de energía'],
  222: [225, 'Gases que contribuyen al efecto invernadero'],
  239: [244, 'Materiales para mejorar la calidad de vida'],
  245: [248, 'Medidas en la comunidad'],
  249: [256, 'Metrología'],
  257: [260, 'Medidas de mitigación y adaptación en tu comunidad ante el cambio climático'],
  265: [268, 'Resolución de problemas'],
  269: [277, 'La conformación de la materia'],
  278: [289, 'Dinámica'],
  290: [299, 'Hidrostática'],
  300: [315, 'Electricidad'],
  316: [325, 'Electromagnetismo'],
};
// Columns reviewed in POS_SyPC_2; ends are limited to the assigned portion when clear.
let assignments = {
  1: [265], 2: [98, 265], 3: [152], 5: [22], 6: [245, [249,252]],
  7: [239, [257,259]], 8: [198, [269,275]], 9: [80,269], 10: [269],
  11: [69,106,195], 12: [41,106,195], 13: [126,278],
  14: [33,47,[106,110],126,[278,286],249], 15: [22], 16: [290],
  17: [115,290], 18: [69,115,190,290], 20: [208,222,[257,259]], 21: [177],
  22: [300,[316,319]], 24: [22,316], 26: [47], 28: [121], 29: [222,257],
  31: [62,249], 32: [14], 38: [103], 39: [27,69,162], 42: [106],
};
const field = process.argv[2] ?? 'saberes-y-pensamiento-cientifico';
const grade = process.argv[3] ?? '2';
assert.ok(['saberes-y-pensamiento-cientifico', 'lenguajes', 'etica-naturaleza-y-sociedades', 'de-lo-humano-y-lo-comunitario'].includes(field));
if (field === 'lenguajes') {
  topics = {
    12: [20, 'El comentario crítico de una obra literaria como instrumento para la reflexión personal'],
    21: [28, 'La diversidad del español mexicano'],
    29: [36, 'El debate y su función para solucionar problemas sociales'],
    52: [58, 'La autobiografía y la crónica como vehículos para el conocimiento personal y comunitario'],
    68: [75, 'Valoración de textos tradicionales y contemporáneos'],
    125: [134, 'El trabajo comunitario y las formas de construir acuerdos en los pueblos indígenas'],
    145: [153, 'Pueblos indígenas y afrodescendientes de México y el mundo'],
    163: [171, 'La expresión de ideas para la construcción de una sociedad incluyente'],
    187: [194, 'Rasgos identitarios y diálogos de los pueblos indígenas'],
    216: [221, 'El lenguaje a través de hablantes nativos y no nativos'],
    227: [230, 'Los textos narrativos como formas para conocer el pasado'],
    249: [256, 'Artivismo con impacto ambiental y reconciliación'],
    257: [264, 'Colectivos y proyectos artísticos en contextos rurales y urbanos'],
    309: [314, 'To\'on, palabra maya para nombrar el “nosotros”'],
  };
  assignments = {
    2: [[21,26],145], 4: [21,163], 6: [187], 7: [[12,17]], 10: [21], 12: [227],
    13: [29], 14: [12], 15: [309], 18: [[249,255]], 21: [257], 22: [68],
    25: [52,[249,255]], 26: [249], 27: [68,[216,218]], 28: [[12,16]], 29: [216],
    31: [[12,16]], 33: [125], 36: [257], 39: [216], 45: [[257,259]],
  };
}
if (grade === '1' && field === 'saberes-y-pensamiento-cientifico') {
  topics = {
    70: [73, 'Introducción a la medición y el cálculo'],
    80: [81, 'Lenguaje algebraico'],
    90: [94, 'Análisis de dispersión de datos'],
    108: [119, 'Obtención y representación de información'],
    144: [153, 'Procedimientos de conteo en matemáticas'],
    159: [169, 'Proporcionalidad y no proporcionalidad'],
    189: [191, 'Trazo de círculos'],
    192: [198, 'Biodiversidad local'],
    234: [240, 'Enfermedades no transmisibles: obesidad y diabetes'],
  };
  assignments = { 3: [108], 7: [90,234], 8: [90,234], 10: [144], 17: [108,159], 18: [70], 23: [108],
    28: [80], 29: [189], 30: [[108,112]], 45: [192] };
} else if (grade === '1' && field === 'etica-naturaleza-y-sociedades') {
  topics = {
    30: [37, 'Características dinámicas de las placas tectónicas'],
    54: [64, 'Distribución y conformación del relieve'],
    201: [205, 'Lucha social por la justicia sin discriminación'],
    308: [309, 'Democracia como forma de organización social'],
    323: [331, 'Movimientos sociales y los derechos humanos en México'],
  };
  assignments = { 5: [30], 13: [54], 25: [201], 26: [323], 32: [323], 34: [308] };
} else if (grade === '1' && field === 'lenguajes') {
  topics = {
    122: [126, 'Las lenguas indígenas y sus recursos lingüísticos'],
    181: [183, 'La narración de sucesos significativos de la comunidad en lenguas indígenas'],
  };
  assignments = { 9: [122,181] };
} else if (grade === '3' && field === 'etica-naturaleza-y-sociedades') {
  topics = {
    80: [86, 'El impacto del pensamiento ilustrado en Occidente'],
    106: [113, 'Las revoluciones liberales del siglo XIX en Europa'],
  };
  assignments = { 16: [80,106], 22: [106], 24: [106] };
} else if (grade === '3' && field === 'de-lo-humano-y-lo-comunitario') {
  topics = {
    12: [17, 'Aplicación de las formas de organización en mi comunidad'],
    64: [70, 'Emprendimientos comunitarios'],
    235: [238, 'La toma de decisiones'],
  };
  assignments = { 3: [235], 5: [12,64], 6: [235], 10: [12], 12: [12] };
} else if (grade === '3' && field === 'saberes-y-pensamiento-cientifico') {
  topics = {
    63: [67, 'Lectura, interpretación y comunicación de gráficas estadísticas'],
    82: [88, 'Eventos independientes y dependientes, y cálculo de su probabilidad de ocurrencia'],
    89: [92, 'Regla de la suma para el cálculo de probabilidades'],
    105: [108, 'Resolución de problemas cuyo planteamiento es una ecuación cuadrática'],
    170: [177, 'Concentración de los contaminantes'],
    178: [191, 'Concentración en mezclas'],
    269: [274, 'Reacción química'],
    299: [306, 'Sustentabilidad'],
    307: [310, 'Termoquímica'],
    315: [318, 'Usos y beneficios de las reacciones químicas'],
    319: [330, 'Las vitaminas, los minerales y el agua'],
  };
  assignments = { 3: [299], 10: [178], 11: [178], 13: [63,105,170,299], 20: [319],
    22: [63], 23: [63], 26: [63], 30: [82,89,307,315],
    37: [63,299,315], 38: [63,269,299,315], 39: [63,299,315] };
} else {
  assert.equal(grade, '2');
  assert.notEqual(field, 'etica-naturaleza-y-sociedades');
}
const root = new URL('../../public/caracoles/data/curricular-development/', import.meta.url);
let added = 0;
let corrected = 0;
const files = [];
for (let ppa = 1; ppa <= (field.startsWith('etica') ? 12 : field.startsWith('de-lo') ? 6 : 15); ppa++) {
  const path = new URL(`grade-${grade}-${field}-ppa-${ppa}.json`, root);
  const raw = readFileSync(path, 'utf8');
  const data = JSON.parse(raw);
  const before = [added, corrected];
  for (const pa of data.development.academicProjects) {
    const refs = pa.sourcePages.conceptBook;
    for (const item of assignments[pa.academicProjectNumber] ?? []) {
      const [startPage, limit] = Array.isArray(item) ? item : [item];
      const [boundary, topicTitle] = topics[startPage];
      const endPage = limit ?? boundary;
      assert.ok(endPage >= startPage && endPage <= boundary);
      const reference = {
        materialId: `grade-${grade}-conceptos-${field}-${{1:'primer',2:'segundo',3:'tercer'}[grade]}-grado`,
        topicTitle, startPage, endPage,
        pagesLabel: startPage === endPage ? `p. ${startPage}` : `pp. ${startPage}-${endPage}`,
        status: 'confirmed-current-edition-full-range',
      };
      const index = refs.findIndex(ref => ref.startPage === startPage);
      if (index < 0) { refs.push(reference); added++; }
      else if (refs[index].topicTitle !== topicTitle || refs[index].endPage !== endPage) {
        refs[index] = reference; corrected++;
      }
    }
  }
  if (added === before[0] && corrected === before[1]) continue;
  const omit = (key, value) => key === 'conceptBook' ? undefined : value;
  assert.equal(JSON.stringify(data, omit), JSON.stringify(JSON.parse(raw), omit));
  const next = JSON.stringify(data, null, 2) + '\n';
  writeFileSync(path, raw.includes('\r\n') ? next.replaceAll('\n', '\r\n') : next);
  files.push(ppa);
}
console.log({ added, corrected, files });
