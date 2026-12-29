const slides = [...document.querySelectorAll('.slide')]
let current = 0
function showSlide(index) {
  current = (index + slides.length) % slides.length
  slides.forEach((slide,i) => slide.hidden = i !== current)
  document.querySelectorAll('[data-slide]').forEach((dot,i) => dot.ariaPressed = String(i === current))
}
function refreshFavorites() {
  document.querySelectorAll('[data-save]').forEach(button => {
    button.ariaPressed = String(localStorage.getItem('favorito-' + button.dataset.save) === '1')
  })
  const favorites = document.querySelector('#favorites')
  if (favorites) {
    favorites.querySelectorAll('article').forEach(card => {
      card.hidden = card.querySelector('button').ariaPressed !== 'true'
    })
    document.querySelector('#empty').hidden = !!favorites.querySelector('article:not([hidden])')
  }
}
window.addEventListener('pageshow', refreshFavorites)
window.addEventListener('storage', refreshFavorites)
document.addEventListener('click', event => {
  const button = event.target.closest('button')
  if (!button) return
  const data = button.dataset
  if (data.step) showSlide(current + Number(data.step))
  if (data.slide) showSlide(Number(data.slide))
  if (data.photo) document.querySelector('.gallery > img').src = button.querySelector('img').src
  if (data.save) {
    const key = 'favorito-' + data.save
    if (button.ariaPressed === 'true') localStorage.removeItem(key)
    else localStorage.setItem(key,'1')
    refreshFavorites()
  }
  if ('add' in data) {
    const pair = button.previousElementSibling.cloneNode(true)
    pair.querySelectorAll('input').forEach(input => input.value = '')
    button.before(pair)
    pair.querySelector('input').focus()
  }
  if ('remove' in data) {
    const pair = button.parentElement
    if (pair.parentElement.querySelectorAll('.pair').length > 1) pair.remove()
    else pair.querySelectorAll('input').forEach(input => input.value = '')
  }
  if (button.matches('.danger') && !confirm(button.textContent + '? Esta ação é permanente.')) event.preventDefault()
})

const imageList = document.querySelector('[name=images]')
if (imageList) {
  const thumbs = document.querySelector('.thumbs')
  function displayImages() {
    const urls = imageList.value.trim().split(/\s+/).filter(Boolean)
    thumbs.replaceChildren()
    urls.forEach((url,index) => {
      const row = document.createElement('div')
      row.className = 'pair'
      const img = document.createElement('img')
      img.alt = 'Foto ' + (index + 1)
      if (/^(https?:\/\/|\/imagem\/|\/public\/)/i.test(url)) img.src = url
      row.append(img)
      for (const action of ['Usar como capa','Remover']) {
        if (!index && action === 'Usar como capa') continue
        const button = document.createElement('button')
        button.type = 'button'
        button.textContent = action
        button.onclick = () => {
          urls.splice(index,1)
          if (action === 'Usar como capa') urls.unshift(url)
          imageList.value = urls.join('\n')
          displayImages()
        }
        row.append(button)
      }
      thumbs.append(row)
    })
  }
  imageList.addEventListener('change',displayImages)
  displayImages()
}
