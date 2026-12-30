'use strict'

// Local compile smoke test with default limits. Only upload.js uses a real project account.
const ci = require('miniprogram-ci')
const assert = require('node:assert/strict')
const path = require('node:path')
class OfflineProject extends ci.Project {
  async attr() { return ci.DefaultProjectAttr }
}

async function compile() {
  const project = new OfflineProject({
    type: 'miniProgram', appid: 'touristappid', projectPath: path.join(__dirname, 'dist'),
    privateKey: 'offline-compile-only'
  })
  const files = await ci.getCompiledResult({ project, setting: { es6: true, minify: true }, threads: 1 })
  for (const name of ['app.js', 'app.json', 'app.wxss', 'pages/ranking/index.wxml',
    'pages/ranking/index.js', 'catalog.js', 'orbits.png']) {
    assert(files[name] && files[name].length, 'Missing ' + name)
  }
  const size = Object.values(files).reduce((n, file) => n + Buffer.byteLength(file), 0)
  assert(size < 2 * 1024 * 1024)
  console.log('Offline miniprogram-ci check passed: ' + size + ' bytes before compression')
}
compile().then(() => process.exit(0), err => {
  console.error(err)
  process.exit(1)
})
