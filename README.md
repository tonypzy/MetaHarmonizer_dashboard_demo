# MetaHarmonizer Review Dashboard Prototype

This directory contains the high-fidelity Streamlit prototype for the MetaHarmonizer curation workflow. It simulates the end-to-end process from file upload to cBioPortal-ready export, providing a human-in-the-loop review interface for AI-generated clinical metadata mappings.

## Core Application Structure

The application is built with a modular architecture that separates UI components, business logic, and session state management.

### Entry Point
- **[app.py](file:///c:/Users/tonypzy/Desktop/programming_files/VisualStudioCode/MetaHarmonizer/output/app.py)**: The main Streamlit entry point. It orchestrates the session lifecycle and high-level UI flow.

### Service Layer (Business Logic)
- **[review_service.py](file:///c:/Users/tonypzy/Desktop/programming_files/VisualStudioCode/MetaHarmonizer/output/review_service.py)**: The core engine for the review workflow. Implements filtering, row-level operations (Approve/Reject/Override), bulk actions, and the undo mechanism.
- **[export_service.py](file:///c:/Users/tonypzy/Desktop/programming_files/VisualStudioCode/MetaHarmonizer/output/export_service.py)**: Evaluates export readiness and handles the generation of final ZIP artifacts for cBioPortal.
- **[metaharmonizer_adapter.py](file:///c:/Users/tonypzy/Desktop/programming_files/VisualStudioCode/MetaHarmonizer/output/metaharmonizer_adapter.py)**: Simulates the MetaHarmonizer AI engine, providing heuristic-based mapping suggestions based on header tokens and sample values.
- **[progress_service.py](file:///c:/Users/tonypzy/Desktop/programming_files/VisualStudioCode/MetaHarmonizer/output/progress_service.py)**: Manages simulated asynchronous job state and UI progress tracking.
- **[data_logic.py](file:///c:/Users/tonypzy/Desktop/programming_files/VisualStudioCode/MetaHarmonizer/output/data_logic.py)**: Handles low-level file parsing, encoding detection, delimiter sniffing, and basic clinical validation.

### Presentation Layer (UI)
- **[ui_components.py](file:///c:/Users/tonypzy/Desktop/programming_files/VisualStudioCode/MetaHarmonizer/output/ui_components.py)**: Reusable Streamlit layout components including the Review Queue, Detail Sidebar, and Upload Panels.
- **[ui_utils.py](file:///c:/Users/tonypzy/Desktop/programming_files/VisualStudioCode/MetaHarmonizer/output/ui_utils.py)**: Utility functions for rendering badges, metric cards, and injecting custom CSS/JS (including keyboard shortcuts).

### Infrastructure & Configuration
- **[state_manager.py](file:///c:/Users/tonypzy/Desktop/programming_files/VisualStudioCode/MetaHarmonizer/output/state_manager.py)**: Provides hybrid persistence using Streamlit `session_state` and local JSON storage in the `.prototype_state` directory.
- **[cbioportal_formatter.py](file:///c:/Users/tonypzy/Desktop/programming_files/VisualStudioCode/MetaHarmonizer/output/cbioportal_formatter.py)**: Translates reviewed mapping data into canonical cBioPortal attribute files (`data_clinical_*.txt`).
- **[api_contracts.py](file:///c:/Users/tonypzy/Desktop/programming_files/VisualStudioCode/MetaHarmonizer/output/api_contracts.py)**: Defines immutable Data Transfer Objects (DTOs) for application-wide state consistency.
- **[constants.py](file:///c:/Users/tonypzy/Desktop/programming_files/VisualStudioCode/MetaHarmonizer/output/constants.py)**: Centralized configuration, CSS theme definition, and a mock clinical ontology library.

## Getting Started

To run the dashboard locally:

1. Ensure all root dependencies are installed (`pip install -r requirements.txt`).
2. Run from the project root:
   ```bash
   streamlit run output/app.py
   ```

## Key Workflows
1. **Upload**: Drag and drop a clinical CSV/TSV. The app validates the file structure and provides a preview.
2. **Review**: AI suggestions are ranked by confidence. Curators can approve, reject, or manually override mappings.
3. **Similarity Actions**: Fix one field and apply the change to similar fields across the whole study in one click.
4. **Export**: Once all required identifiers are mapped and unresolved rows are cleared, download a production-ready cBioPortal bundle.
