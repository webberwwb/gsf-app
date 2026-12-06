const MAX_EDGE = 1600

function scaledSize(width, height) {
  const edge = Math.max(width, height)
  const scale = edge > MAX_EDGE ? MAX_EDGE / edge : 1
  return {
    width: Math.max(1, Math.round(width * scale)),
    height: Math.max(1, Math.round(height * scale)),
  }
}

function canvasJpeg(source, width, height) {
  const canvas = document.createElement('canvas')
  const size = scaledSize(width, height)
  canvas.width = size.width
  canvas.height = size.height
  const context = canvas.getContext('2d')
  if (!context) return Promise.resolve(null)
  context.drawImage(source, 0, 0, size.width, size.height)
  return new Promise((resolve) => {
    canvas.toBlob((blob) => resolve(blob), 'image/jpeg', 0.8)
  })
}

async function fromImageBitmap(file) {
  if (typeof createImageBitmap !== 'function') return null
  const bitmap = await createImageBitmap(file, { imageOrientation: 'from-image' })
  try {
    return await canvasJpeg(bitmap, bitmap.width, bitmap.height)
  } finally {
    bitmap.close?.()
  }
}

function fromImageElement(file) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file)
    const image = new Image()
    image.onload = async () => {
      try {
        resolve(await canvasJpeg(image, image.naturalWidth || image.width, image.naturalHeight || image.height))
      } catch (error) {
        reject(error)
      } finally {
        URL.revokeObjectURL(url)
      }
    }
    image.onerror = () => {
      URL.revokeObjectURL(url)
      reject(new Error('image decode failed'))
    }
    image.src = url
  })
}

export function httpPhotoUrl(value) {
  return value && /^https?:\/\//i.test(String(value)) ? String(value) : ''
}

/** Shrink a phone photo before upload. Falls back to the original file. */
export async function compressDeliveryPhoto(file) {
  try {
    const blob = (await fromImageBitmap(file)) || (await fromImageElement(file))
    if (!blob) return file
    return new File([blob], 'delivery.jpg', { type: 'image/jpeg' })
  } catch {
    return file
  }
}
