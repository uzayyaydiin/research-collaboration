# Scientific Collaboration Network

Academic dashboard for Uzay Aydın (ORCID: 0009-0004-7216-030X), designed for embedding in Google Sites.

The dashboard uses OpenAlex publication authorships to identify co-authors and their publication-level institutional affiliations. Institutions are deduplicated by OpenAlex identifiers. Counts represent shared publications, not formal institutional agreements. Missing affiliations and indexing delays may affect coverage. The researcher's own affiliations are excluded from the external institution count.

## Deployment
Enable GitHub Pages from the main branch, root directory, under Settings → Pages. The dashboard reads a periodically refreshed data.json file. Configure an OpenAlex API key as a repository Actions secret named OPENALEX_API_KEY if required. Run the refresh workflow manually for initial data.
