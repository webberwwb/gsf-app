<template>
  <div
    class="product-thumb"
    role="img"
    :aria-label="alt"
    :style="{ backgroundImage: `url(${JSON.stringify(src)})` }"
  />
</template>

<script>
// iOS WebKit sometimes paints the bytes of one <img> request into another <img>
// on image-heavy lists, so a product card shows a different product's photo
// while its src is correct. Background images do not go through that path.
export default {
  name: 'ProductThumb',
  props: {
    src: { type: String, required: true },
    alt: { type: String, default: '' }
  }
}
</script>

<style scoped>
.product-thumb {
  width: 100%;
  height: 100%;
  background-position: center;
  background-repeat: no-repeat;
  background-size: cover;
}
</style>
