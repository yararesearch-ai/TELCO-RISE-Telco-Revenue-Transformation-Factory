# Feature Specifications (`specs/`)

Every significant capability gets a numbered folder before implementation begins:

```text
specs/
└── NNN-feature-name/
    ├── spec.md         # What is being built, why, and non-goals
    ├── design.md       # Interfaces, schemas, edge cases, and module layout
    ├── tasks.md        # Small, testable implementation checklist
    └── acceptance.md   # Measurable verification criteria and test commands
```

Use `.agents/templates/feature-spec-template.md` when starting a new spec.
