'use strict'

// Upload a development build only. Review and public release stay with the owner.
const path = require('node:path')
const { build } = require('./build')
const { lastClosed } = require('./src/stats')

function options(through, env, now) {
  if (env.GITHUB_REF !== 'refs/heads/master') throw Error('Only master may upload')
  if (through !== lastClosed(now)) throw Error('The catalog must cover the most recent complete month')
  if (!/^wx[0-9a-f]{16}$/i.test(env.WECHAT_APPID || '')) throw Error('Set the WECHAT_APPID repository variable')
  const key = (env.WECHAT_UPLOAD_KEY || '').trim()
  if (!key.startsWith('-----BEGIN ') || !key.includes('PRIVATE KEY-----') || !key.includes('-----END ')) {
    throw Error('Set the WECHAT_UPLOAD_KEY secret to the complete multiline upload key')
  }
  const [year, month] = through.split('-')
  return {
    project: {
      type: 'miniProgram', appid: env.WECHAT_APPID, privateKey: key + '\n',
      projectPath: path.join(__dirname, 'dist')
    },
    version: year + '.' + Number(month) + '.' + Number(env.GITHUB_RUN_NUMBER),
    desc: '近地小行星发现统计 · 数据截至 ' + through + ' 月末',
    robot: 1, setting: { es6: true, minify: true }
  }
}

async function upload() {
  const { through } = build()
  const opts = options(through, process.env)
  delete process.env.WECHAT_UPLOAD_KEY
  const ci = require('miniprogram-ci')
  const project = new ci.Project(opts.project)
  try {
    await ci.upload({ ...opts, project, onProgressUpdate: () => {} })
  } catch (error) {
    const code = String(error.code || error.errCode || '')
    throw Error('WeChat upload failed' + (/^-?\d+$/.test(code) ? ' (' + code + ')' : '') +
      '. Verify AppID, upload key, allowed runner IP and project permissions.')
  }
  console.log('WeChat development build ' + opts.version + ' uploaded. Review and release manually.')
}

if (require.main === module) upload().catch(error => {
  console.error(error.message)
  process.exitCode = 1
})

module.exports = { options }
