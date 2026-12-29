// Public card links exclude the letter, gift dedication and all embedded images.
function shareableCardFields(payload) {
  const fields = ['speciesId', 'stats', 'verdict', 'stamps'];
  return Object.fromEntries(fields.filter(key => Object.hasOwn(payload, key))
    .map(key => [key, payload[key]]));
}
