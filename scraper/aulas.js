// Lista de fontes a capturar (EXEMPLO — substitua pelos seus valores).
//
// Cada entrada aceita em `source`:
//   - URL do embed do seu player de video:  "https://seu-player.exemplo.com/embed/<id>"
//   - URL da pagina que contem o video:     "https://seu-site.exemplo.com/pagina/<id>"
//   - Apenas o ID do video:                 "<id-do-video>"
//
// `disciplina` vira o nome da pasta em content/disciplinas/

export const DISCIPLINA = "minha-disciplina";
export const PROFESSOR = "Nome do Autor";

// Exemplos genericos — substitua pelos seus dados
export const AULAS = [
  { modulo: 1, aula: 1, titulo: "Exemplo 01", professor: PROFESSOR, source: "https://exemplo.com/01" },
  { modulo: 1, aula: 2, titulo: "Exemplo 02", professor: PROFESSOR, source: "https://exemplo.com/02" },
  { modulo: 2, aula: 1, titulo: "Exemplo 03", professor: PROFESSOR, source: "https://exemplo.com/03" },
  // Adicione quantas precisar...
];
