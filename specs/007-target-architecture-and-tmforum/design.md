# Design - Spec 007: `RISE Architect`

## Modules
- `src/telco_rise/schemas/architecture.py`: `TmfApiMapping`, `DataOwnershipRule`, `TargetArchitectureSpec`.
- `src/telco_rise/architect/generator.py`: `generate_target_architecture(source_dir, family_filter)` and `render_architecture_markdown(spec)`.
- `src/telco_rise/cli/app.py`: `rise architect <source_dir> [--family] [--output] [--report] [--json]`.
- `src/telco_rise/mcp_server.py`: `generate_architecture_blueprint(source_dir, family_filter)` tool.
- `src/telco_rise/api/app.py`: `GET /api/architect` + static mount of `apps/web/build/` on `/` when built.
- `apps/web/src/routes/+page.svelte`: Adds `5. Target Architecture` view showing Platform Decision, TM Forum API boundary table, Data Ownership Matrix, and Mermaid source preview.
