# Binyang Liu · [rbliu.github.io](https://rbliu.github.io/)

Personal website of Binyang Liu (刘滨阳), Senior Engineer at Purple Mountain Observatory, Chinese Academy of Sciences, Nanjing, China. Built with Jekyll and hosted on GitHub Pages.

[About](https://rbliu.github.io/) · [Research](https://rbliu.github.io/research/) · [Publications](https://rbliu.github.io/publications/) · [CV](https://rbliu.github.io/cv/) · [NEA discoveries](https://rbliu.github.io/nea/)

## Research and publications

My research spans wide-field survey image processing, gravitational lensing by galaxy clusters, astronomical transients and asteroid surveys. The [research page](https://rbliu.github.io/research/) describes these projects. The Ph.D. entry in my [CV](https://rbliu.github.io/cv/) links to my academic family tree.

[About](index.html), [Publications](publications.html) and the [CV](cv.html) share a [single bibliography](_data/papers.json). About highlights recent astronomy papers. The longer lists link to journal articles and preprints separately when both are available.

## Near-Earth asteroid discoveries

The [interactive chart](https://rbliu.github.io/nea/) shows how many near-Earth asteroids (NEAs) each country or region has discovered. Select a month to compare cumulative totals or discoveries since January of that year. The chart opens at the latest complete month available and supports English and Chinese.

The discovery records come from the Minor Planet Center (MPC). The country rankings use this project's [attribution rules](_nea/rules.json). Each discovery is credited to the country leading the survey, falling back to the observing site's location when the lead country cannot be verified. Europe is grouped together and Russia is listed separately. The counts exclude near-Earth comets.

[Monthly data](nea/data.json) · [Sources and methodology](_nea/README.md) · [WeChat Mini Program](_nea/wechat/README.md)

## Monthly updates

GitHub Actions runs two scheduled workflows on the first day of each month. Times below are Beijing time (UTC+8).

| Scheduled time | Workflow | What it updates |
| --- | --- | --- |
| 09:17 | [Publications](https://github.com/rbliu/rbliu.github.io/actions/workflows/publications-monthly.yml) | Checks for new papers and journal DOIs, commits bibliography changes and verifies all three live lists. |
| 11:23 | [NEA discoveries](https://github.com/rbliu/rbliu.github.io/actions/workflows/nea-monthly.yml) | Validates MPC records through the previous month, updates the chart data and triggers the [WeChat build](https://github.com/rbliu/rbliu.github.io/actions/workflows/nea-wechat.yml). |

The Mini Program bundles the same data as the website for offline use. Uploading a development build is optional. An administrator submits it for review and publishes the approved release.

For manual runs and validation, see the [publication update guide](_publications/README.md) and the [NEA update guide](_nea/README.md).

## Site history

First committed on 16 August 2017. The original site used a template from [mukosame](https://mukosame.github.io/) based on a design by [BeiYuu](https://beiyuu.com/).
