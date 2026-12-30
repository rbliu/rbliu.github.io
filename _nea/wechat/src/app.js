App({
  onLaunch() {
    if (!wx.getUpdateManager) return
    const updates = wx.getUpdateManager()
    updates.onUpdateReady(() => {
      wx.showModal({
        title: '有新版本',
        content: '现在重新打开并加载最新统计吗？',
        success: res => { if (res.confirm) updates.applyUpdate() }
      })
    })
  }
})
