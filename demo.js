// Exemplos editoriais locais. Os destinos são buscas, sem comissão.
const examples = [
  ['Fone de ouvido sem fio', 'Eletrônicos', 'Mais liberdade para ouvir música, trabalhar e curtir seus podcasts favoritos.', 'O formato over-ear envolve as orelhas. Para usar por várias horas, observe o peso e a pressão da haste. Se costuma fazer reuniões, confira também a qualidade do microfone.', 'Formato: over-ear\nConexão: Bluetooth', 'Mercado Livre'],
  ['Tênis Nike vermelho', 'Esporte', 'Um toque de cor para a caminhada e o dia a dia.', 'O cabedal em tecido favorece a ventilação. Meça o pé do calcanhar ao dedo mais longo e compare com a tabela da loja antes de escolher o tamanho.', 'Cor: vermelho\nFechamento: cadarço', 'Shopee'],
  ['Relógio minimalista branco', 'Acessórios', 'Um desenho discreto que combina com looks casuais.', 'A caixa redonda e a pulseira clara formam um conjunto leve no pulso. Confira o diâmetro da caixa e a medida da pulseira na ficha do modelo.', 'Mostrador: redondo\nCor: branco', 'AliExpress'],
  ['Chanel N°5 Eau de Parfum', 'Beleza', 'Um clássico floral com notas de rosa e jasmim.', 'A fragrância combina flores com um fundo quente de baunilha. Confira o volume do frasco e a reputação da loja. A versão Eau de Parfum tem composição própria.', 'Família: floral\nVersão: Eau de Parfum', 'Mercado Livre'],
  ['Café especial em grãos', 'Casa', 'Para ajustar a moagem ao seu jeito de preparar café.', 'Prefira embalagens que informem a data da torra. Comece com uma moagem média para café filtrado e ajuste conforme a velocidade da extração.', 'Apresentação: grãos\nUso: moagem na hora', 'Shopee'],
  ['Teclado compacto branco', 'Eletrônicos', 'Mais espaço para o mouse na mesa de trabalho.', 'O formato reduzido dispensa o bloco numérico lateral. Se escreve em português, confira o padrão das teclas e a presença do Ç.', 'Perfil: baixo\nFormato: compacto', 'AliExpress'],
  ['Câmera instantânea retrô', 'Eletrônicos', 'Fotos impressas para guardar e compartilhar.', 'A revelação acontece no próprio filme. Antes de escolher, pesquise a disponibilidade dos cartuchos compatíveis e o custo por foto.', 'Tipo: instantânea\nMídia: filme', 'Mercado Livre'],
  ['Garrafa verde reutilizável', 'Esporte', 'Para ter água sempre por perto durante o treino.', 'A tampa de rosca facilita o transporte. Confira se o diâmetro cabe no suporte da bicicleta ou no bolso lateral da mochila.', 'Cor: verde\nTampa: rosca', 'Shopee']
]
const search = {
  'Mercado Livre': 'https://lista.mercadolivre.com.br/',
  Shopee: 'https://shopee.com.br/search?keyword=',
  AliExpress: 'https://www.aliexpress.com/wholesale?SearchText='
}
export default examples.map(([name, category, summary, description, specs, store], index) => ({
  name, category, summary, description, specs, demo: true, published: true,
  featured: index < 3, images: ['/public/' + index + '.jpg'], videos: [],
  offers: [[store, search[store] + encodeURIComponent(name)]]
}))
