# Monthly publication updates

The [Monthly publications workflow](https://github.com/rbliu/rbliu.github.io/actions/workflows/publications-monthly.yml) runs on GitHub-hosted Linux runners on the first day of each month at 01:17 UTC (09:17 in Beijing). The separate NEA workflow does not depend on this job.

Use **Run workflow** on `master` to rerun. Check **dry_run** to test the candidate file in the disposable runner without uploading any changes or rebuilding the website. Read the job summary for record counts, unresolved leads, access limitations and changes. The only data file that the scheduled job commits is `_data/papers.json`. No change means no commit. After a push the workflow requests a Pages build and checks all three live lists. A manual publishing run also requests a build, so it can recover from a failed Pages deployment. A conflicting push stops the run without overwriting remote work.

## Sources and decisions

* Match [ORCID](https://orcid.org/0000-0002-0561-7937) and [Crossref](https://api.crossref.org/works?filter=orcid:0000-0002-0561-7937) records and look up journal metadata by DOI and title. The [arXiv API](https://info.arxiv.org/help/api/index.html) and arXiv records in [DataCite](https://api.datacite.org/) cover Binyang Liu and Bin-Yang Liu. Recheck existing preprints each run.
* The [public Google Scholar profile](https://scholar.google.com/citations?user=WcBNVcEAAAAJ) supplies candidate titles if accessible. No login or challenge bypass is attempted. The [NASA ADS API](https://github.com/adsabs/adsabs-dev-api) is optional. A repository Actions secret named `ADS_API_TOKEN` enables its ORCID search. Never put a token in a file. Missing sources are reported. The workflow stops without rewriting the catalog when no Crossref metadata is available.
* Verify author identity by ORCID, affiliation or full name with corroborating profile, coauthor or known preprint evidence. Check DOI, arXiv ID without version suffix and normalized titles. Report uncertain candidates instead of adding them. A DOI starting with `10.48550/arXiv.` identifies a preprint, not a journal article.
* Keep earlier work, author annotations and manually curated records. Replace confirmed preprints with the journal article and retain the original arXiv link. New records have a date for sorting. Publications and CV show the entire bibliography. About shows the first three astronomy journal articles.
* Display the full publication DOI and link both the title and DOI to the published work. Use a separate “arXiv preprint” link for an earlier version. Only standalone preprints display their arXiv ID in place of a DOI. The live check compares each link and its label with the catalog on all three pages.

## Local tests (optional)

Run from the repository root with Python 3.11 or later. No additional packages are required.

```sh
python3 -m unittest discover -s _publications
python3 _publications/update.py
python3 _publications/check_papers.py --live
```

The update command only saves the catalog when called with `--write`. Check the proposed diff and the workflow summary before manually resolving uncertain matches.
