"""Results table component with pagination and export."""
import streamlit as st
import pandas as pd
from typing import Optional
from io import BytesIO


def render_results_table(
    data: pd.DataFrame,
    query_id: Optional[str] = None,
    rows_per_page: int = 50
) -> None:
    """
    Render query results as paginated table with export options.
    
    Args:
        data: DataFrame with query results
        query_id: Unique identifier for this query (for export filenames)
        rows_per_page: Number of rows per page
    """
    if data is None or data.empty:
        st.info("No results to display")
        return
    
    total_rows = len(data)
    total_cols = len(data.columns)
    
    st.subheader("📊 Query Results")
    st.write(f"**{total_rows:,} rows × {total_cols} columns**")
    
    # Export buttons
    col1, col2, col3 = st.columns([1, 1, 4])
    
    with col1:
        # CSV export
        csv = data.to_csv(index=False)
        st.download_button(
            label="📥 Download CSV",
            data=csv,
            file_name=f"query_results_{query_id or 'export'}.csv",
            mime="text/csv",
            use_container_width=True
        )
    
    with col2:
        # Excel export
        try:
            buffer = BytesIO()
            with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
                data.to_excel(writer, index=False, sheet_name='Results')
            excel_data = buffer.getvalue()
            
            st.download_button(
                label="📥 Download Excel",
                data=excel_data,
                file_name=f"query_results_{query_id or 'export'}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )
        except Exception as e:
            st.error(f"Excel export failed: {e}")
    
    # Display dataframe with pagination
    if total_rows > rows_per_page:
        # Calculate pages
        total_pages = (total_rows + rows_per_page - 1) // rows_per_page
        
        # Page selector
        if 'current_page' not in st.session_state:
            st.session_state.current_page = 0
        
        col1, col2, col3 = st.columns([1, 2, 1])
        
        with col1:
            if st.button("⬅️ Previous", disabled=st.session_state.current_page == 0):
                st.session_state.current_page -= 1
                st.rerun()
        
        with col2:
            st.write(f"Page {st.session_state.current_page + 1} of {total_pages}")
        
        with col3:
            if st.button("Next ➡️", disabled=st.session_state.current_page >= total_pages - 1):
                st.session_state.current_page += 1
                st.rerun()
        
        # Display current page
        start_idx = st.session_state.current_page * rows_per_page
        end_idx = min(start_idx + rows_per_page, total_rows)
        page_data = data.iloc[start_idx:end_idx]
        
        st.dataframe(page_data, use_container_width=True, height=400)
        st.caption(f"Showing rows {start_idx + 1} to {end_idx} of {total_rows:,}")
    else:
        # Display all data if under limit
        st.dataframe(data, use_container_width=True, height=400)
