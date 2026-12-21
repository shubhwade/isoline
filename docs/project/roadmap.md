# Roadmap

## Release blockers

1. Validate the provider contracts on consented, dated fixtures. Include mixed reporting currencies,
   revised SEC filings, short fiscal years and companies whose quote unit is a currency subdivision.
   Confirm the optional FMP plan, authentication and supported statement fields.
2. Verify two additional model input sets before assigning scores. Ohlson (1980) needs the
   correctly rebased GNP price-level index and funds from operations. Operating cash flow is not
   an automatic substitute. Mohanram (2005) needs comparable industry-year medians, quarterly
   variability and separately disclosed advertising and R&D. A hand-picked list of two companies
   cannot stand in for the industry. Neither score is emitted in this preview.
3. Verify per-metric source periods across all legacy exports, improve the reasons for unavailable
   ratios, and validate auditor changes against filing disclosures. Test coverage and accessibility
   on the full operating-system matrix remain release gates.
4. Run the [release checklist](release-process.md) and verify the public deployments.

## After the data checks

- Add independently licensed index membership with effective dates. Today the CLI accepts
  user-maintained lists and named example groups.
- Extend keyboard-first TUI views to peers, saved watchlists and screening.
- Add sector-specific models only when providers supply bank capital, net interest and REIT adjustments.
- Evaluate dividend and earnings-power models before introducing Monte Carlo distributions.
- Consider portfolio weighting and a local-only HTTP API once the SDK contracts stabilize.
