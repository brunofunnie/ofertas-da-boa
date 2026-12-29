import { createServer } from 'node:http'
import { DatabaseSync } from 'node:sqlite'
import { mkdirSync, readFileSync } from 'node:fs'
import { randomBytes, timingSafeEqual, createHash } from 'node:crypto'
import demo from './demo.js'
import { home, detail, admin, edit, page } from './views.js'

mkdirSync(process.env.DATA_DIR || 'data', { recursive: true })
const db = new DatabaseSync((process.env.DATA_DIR || 'data') + '/vitrine.sqlite3')
db.exec(`CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS images(id INTEGER PRIMARY KEY AUTOINCREMENT, mime TEXT, bytes BLOB);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY)`)
const insert = db.prepare('INSERT INTO products(data) VALUES(?)')
function transaction(action) {
  db.exec('BEGIN IMMEDIATE')
  try {
    action()
    db.exec('COMMIT')
  } catch (error) {
    db.exec('ROLLBACK')
    throw error
  }
}
transaction(() => {
  if (db.prepare("INSERT OR IGNORE INTO settings VALUES('initialized')").run().changes)
    demo.toReversed().forEach(product => insert.run(JSON.stringify(product)))
})
function products() {
  return db.prepare('SELECT * FROM products ORDER BY id DESC').all().map(row => ({
    id: row.id, ...JSON.parse(row.data)
  }))
}
const csrf = randomBytes(32).toString('hex')
const password = process.env.ADMIN_PASSWORD
const hash = value => createHash('sha256').update(value).digest()
const expected = hash('Basic ' + Buffer.from('admin:' + password).toString('base64'))
function check(condition, message) {
  if (!condition) throw Object.assign(new Error(message), { status: 400 })
}
function webUrl(value) {
  check(URL.canParse(value) && ['https:', 'http:'].includes(new URL(value).protocol), 'Use um link completo com https:// ou http://.')
  return new URL(value).href
}
async function parseForm(req) {
  const chunks = []
  let size = 0
  for await (const chunk of req) {
    size += chunk.length
    check(size <= 25 * 1024 * 1024, 'Envie até 25 MB por vez.')
    chunks.push(chunk)
  }
  const body = new Response(Buffer.concat(chunks), { headers: { 'Content-Type': req.headers['content-type'] } })
  return body.formData().catch(() => check(false, 'Formulário inválido.'))
}
async function save(form) {
  const field = key => String(form.get(key) || '').trim()
  check(field('csrf') === csrf, 'Reabra o painel e tente de novo.')
  const uploads = []
  for (const file of form.getAll('upload')) {
    if (!file.size) continue
    check(['image/jpeg','image/webp','image/png','image/avif'].includes(file.type), 'Use JPG, PNG, WebP ou AVIF.')
    uploads.push([file.type, Buffer.from(await file.arrayBuffer())])
  }
  transaction(() => {
    const id = Number(field('id'))
    const original = products().find(p => p.id === id)
    if (id) check(original, 'Este produto já foi removido.')
    if (field('action') === 'clear') {
      db.exec("DELETE FROM products WHERE json_extract(data,'$.demo') = 1")
    } else if (field('action') === 'delete') {
      db.prepare('DELETE FROM products WHERE id=?').run(id)
    } else {
      function pairs(key) {
        const urls = form.getAll(key + 'Url')
        return form.getAll(key).flatMap((label, i) => {
          const url = urls[i].trim()
          if (!label.trim() && !url) return []
          check(label.trim() && url, 'Preencha o nome e o link em cada linha.')
          return [[label.trim(), webUrl(url)]]
        })
      }
      const images = field('images').split(/\s+/).filter(Boolean).map(url =>
        original?.images.includes(url) ? url : webUrl(url))
      for (const upload of uploads) {
        images.push('/imagem/' + db.prepare('INSERT INTO images(mime,bytes) VALUES(?,?)').run(...upload).lastInsertRowid)
      }
      const product = {
        name: field('name'), category: field('category'), summary: field('summary'),
        description: field('description'), specs: field('specs'), images,
        offers: pairs('offer'), videos: pairs('video'),
        featured: form.has('featured'), published: form.has('published')
      }
      product.demo = Boolean(original?.demo && product.offers.some(([,url]) => original.offers.some(([,old]) => old === url)))
      check(product.name && product.category, 'Informe nome e categoria.')
      check(!product.published || (images.length && product.offers.length && product.description),
        'Para publicar, inclua imagem, descrição e pelo menos uma oferta.')
      const data = JSON.stringify(product)
      if (id) db.prepare('UPDATE products SET data=? WHERE id=?').run(data, id)
      else insert.run(data)
    }
    db.exec(`DELETE FROM images WHERE NOT EXISTS (
      SELECT 1 FROM products, json_each(products.data,'$.images') AS photo
      WHERE photo.value='/imagem/' || images.id)`)
  })
}

createServer(async (req, res) => {
  const url = new URL(req.url, 'http://localhost')
  const path = url.pathname
  res.setHeader('X-Content-Type-Options','nosniff')
  res.setHeader('Content-Security-Policy', "default-src 'self'; img-src 'self' https: http:; frame-src https://www.youtube-nocookie.com; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
  function send(body, status = 200, type = 'text/html; charset=utf-8') {
    res.writeHead(status, { 'Content-Type': type })
    res.end(body)
  }
  try {
    if (/^\/public\/(style\.css|app\.js|[0-7]\.jpg)$/.test(path)) {
      const mime = { css: 'text/css', js: 'text/javascript', jpg: 'image/jpeg' }
      return send(readFileSync('.' + path), 200, mime[path.split('.').pop()])
    }
    if (/^\/imagem\/\d+$/.test(path)) {
      const image = db.prepare('SELECT * FROM images WHERE id=?').get(path.split('/')[2])
      if (image) return send(image.bytes, 200, image.mime)
    }
    if (path === '/admin' || path === '/admin/') {
      res.setHeader('Cache-Control','no-store')
      if (!password) return send('Configure ADMIN_PASSWORD para acessar o painel.', 503)
      if (!timingSafeEqual(expected, hash(req.headers.authorization || ''))) {
        res.setHeader('WWW-Authenticate','Basic realm="Ofertas da Boa", charset="UTF-8"')
        return send('Entre com a conta de administrador.', 401)
      }
      if (req.method === 'POST') {
        await save(await parseForm(req))
        res.writeHead(303, { Location: '/admin' })
        return res.end()
      }
      const all = products()
      const id = url.searchParams.get('editar')
      if (!id) return send(admin(all, csrf))
      const product = all.find(p => p.id === Number(id))
      if (product || id === 'novo') return send(edit(product, all, csrf))
    }
    const visible = products().filter(p => p.published)
    if (path === '/') return send(home(visible, url.searchParams))
    const product = visible.find(p => path === '/produto/' + p.id)
    if (product) return send(detail(product, visible))
    send(page('Página não encontrada', '<h1>Página não encontrada</h1><a href="/">Voltar à vitrine</a>'), 404)
  } catch (error) {
    if (!error.status) console.error(error)
    send(error.status ? error.message : 'Erro ao carregar a página.', error.status || 500, 'text/plain; charset=utf-8')
  }
}).listen(Number(process.env.PORT || 8000))
