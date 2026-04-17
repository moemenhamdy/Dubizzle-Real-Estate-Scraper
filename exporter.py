"""
Enhanced Excel export functionality with rich formatting and charts
"""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import BarChart, PieChart, Reference
from openpyxl.utils import get_column_letter
from datetime import datetime

from config import (
    PROPERTY_TYPE_OPTIONS, PURPOSE_OPTIONS, EXCEL_COLORS, 
    EXCEL_HEADERS, EXCEL_COLUMN_WIDTHS, EXCEL_HEADER_HEIGHT, EXCEL_DATA_ROW_HEIGHT
)
from utils import calculate_statistics, print_success, print_info


class ExcelExporter:
    """Enhanced Excel exporter with formatting and visualizations"""
    
    def __init__(self, listings, search_params):
        """
        Initialize exporter
        
        Args:
            listings (list): List of listing dictionaries
            search_params (dict): Search configuration
        """
        self.listings = listings
        self.search_params = search_params
        self.stats = calculate_statistics(listings)
        self.wb = Workbook()
        
        # Color definitions
        self.colors = EXCEL_COLORS
        
        # Style definitions
        self._define_styles()
        
    def _define_styles(self):
        """Define reusable styles"""
        # Header style
        self.header_fill = PatternFill(
            start_color=self.colors['DARK_BLUE'], 
            end_color=self.colors['DARK_BLUE'], 
            fill_type="solid"
        )
        self.header_font = Font(name='Aptos', size=11, bold=True, color="FFFFFF")
        self.header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        
        # Borders
        self.soft_border = Border(
            left=Side(style='thin', color=self.colors['BORDER_COLOR']),
            right=Side(style='thin', color=self.colors['BORDER_COLOR']),
            top=Side(style='thin', color=self.colors['BORDER_COLOR']),
            bottom=Side(style='thin', color=self.colors['BORDER_COLOR'])
        )
        self.header_border = Border(
            left=Side(style='thin', color=self.colors['DARK_BLUE']),
            right=Side(style='thin', color=self.colors['DARK_BLUE']),
            top=Side(style='medium', color=self.colors['DARK_BLUE']),
            bottom=Side(style='medium', color=self.colors['DARK_BLUE'])
        )
        
        # Data fonts and alignments
        self.data_font = Font(name='Aptos', size=10)
        self.data_font_bold = Font(name='Aptos', size=10, bold=True)
        self.center_align = Alignment(horizontal="center", vertical="center")
        self.left_align = Alignment(horizontal="left", vertical="center", wrap_text=True)
        self.right_align = Alignment(horizontal="right", vertical="center")
        
        # Fills
        self.alt_fill_1 = PatternFill(
            start_color=self.colors['ROW_ALT_1'], 
            end_color=self.colors['ROW_ALT_1'], 
            fill_type="solid"
        )
        self.alt_fill_2 = PatternFill(
            start_color=self.colors['ROW_ALT_2'], 
            end_color=self.colors['ROW_ALT_2'], 
            fill_type="solid"
        )
        
        # Special fonts
        self.link_font = Font(name='Aptos', size=10, color=self.colors['ROYAL_BLUE'], underline='single')
        self.price_font = Font(name='Aptos', size=10, bold=True, color=self.colors['GREEN'])
    
    def create_summary_sheet(self):
        """Create an enhanced summary sheet with statistics"""
        print_info("Creating summary sheet...")
        
        summary_ws = self.wb.create_sheet("📊 Summary & Stats", 0)
        summary_ws.sheet_properties.tabColor = self.colors['ACCENT_BLUE']
        
        # Set column widths
        summary_ws.column_dimensions['A'].width = 4
        summary_ws.column_dimensions['B'].width = 25
        summary_ws.column_dimensions['C'].width = 35
        
        # Title
        summary_ws.merge_cells('B2:C2')
        title_cell = summary_ws.cell(row=2, column=2)
        title_cell.value = "📋 DUBIZZLE SEARCH REPORT"
        title_cell.font = Font(name='Aptos', size=20, bold=True, color=self.colors['DARK_BLUE'])
        title_cell.alignment = Alignment(horizontal="left", vertical="center")
        
        # Subtitle
        summary_ws.merge_cells('B3:C3')
        sub_cell = summary_ws.cell(row=3, column=2)
        sub_cell.value = datetime.now().strftime("Generated on %B %d, %Y at %I:%M %p")
        sub_cell.font = Font(name='Aptos', size=10, italic=True, color=self.colors['GREY'])
        sub_cell.alignment = Alignment(horizontal="left", vertical="center")
        
        # Divider
        divider_fill = PatternFill(
            start_color=self.colors['ACCENT_BLUE'], 
            end_color=self.colors['ACCENT_BLUE'], 
            fill_type="solid"
        )
        for col in range(2, 4):
            summary_ws.cell(row=4, column=col).fill = divider_fill
        summary_ws.row_dimensions[4].height = 3
        
        # Search parameters section
        self._add_search_params_section(summary_ws, start_row=6)
        
        # Results section
        self._add_results_section(summary_ws, start_row=14)
        
        # Top locations section
        self._add_top_locations_section(summary_ws, start_row=22)
        
    def _add_search_params_section(self, ws, start_row):
        """Add search parameters section"""
        label_font = Font(name='Aptos', size=11, bold=True, color=self.colors['TEXT_DARK'])
        value_font = Font(name='Aptos', size=11, color=self.colors['DARK_BLUE'])
        section_font = Font(name='Aptos', size=13, bold=True, color=self.colors['ACCENT_BLUE'])
        param_fill = PatternFill(
            start_color=self.colors['LIGHT_BLUE'], 
            end_color=self.colors['LIGHT_BLUE'], 
            fill_type="solid"
        )
        
        ws.cell(row=start_row, column=2, value="🔍 SEARCH PARAMETERS").font = section_font
        
        purpose_text = PURPOSE_OPTIONS[self.search_params['purpose']]
        property_type_text = PROPERTY_TYPE_OPTIONS[self.search_params['property_type']]
        
        params = [
            ("Purpose", purpose_text),
            ("Location", self.search_params['location']),
            ("Property Type", property_type_text),
        ]
        
        if self.search_params.get('area'):
            area_min, area_max = self.search_params['area']
            area_text = f"{area_min:,} - {area_max:,} sqm" if area_max else f"{area_min:,}+ sqm"
            params.append(("Area Range", area_text))
            
        if self.search_params.get('price'):
            price_min, price_max = self.search_params['price']
            price_text = f"EGP {price_min:,} - {price_max:,}" if price_max else f"EGP {price_min:,}+"
            params.append(("Price Range", price_text))
        
        for i, (label, value) in enumerate(params):
            row = start_row + 1 + i
            cell_b = ws.cell(row=row, column=2, value=label)
            cell_c = ws.cell(row=row, column=3, value=value)
            cell_b.font = label_font
            cell_c.font = value_font
            cell_b.alignment = Alignment(horizontal="right", vertical="center")
            cell_c.alignment = Alignment(horizontal="left", vertical="center")
            cell_b.fill = param_fill
            cell_c.fill = param_fill
            cell_b.border = self.soft_border
            cell_c.border = self.soft_border
    
    def _add_results_section(self, ws, start_row):
        """Add results statistics section"""
        section_font = Font(name='Aptos', size=13, bold=True, color=self.colors['ACCENT_BLUE'])
        label_font = Font(name='Aptos', size=11, bold=True, color=self.colors['TEXT_DARK'])
        value_font = Font(name='Aptos', size=11, color=self.colors['DARK_BLUE'])
        highlight_font = Font(name='Aptos', size=16, bold=True, color=self.colors['ACCENT_BLUE'])
        
        ws.cell(row=start_row, column=2, value="📈 RESULTS & STATISTICS").font = section_font
        
        # Total listings
        ws.cell(row=start_row + 1, column=2, value="Total Listings").font = label_font
        count_cell = ws.cell(row=start_row + 1, column=3, value=self.stats.get('total_count', 0))
        count_cell.font = highlight_font
        count_cell.alignment = Alignment(horizontal="left", vertical="center")
        
        # Price statistics
        if self.stats.get('avg_price'):
            ws.cell(row=start_row + 2, column=2, value="Average Price").font = label_font
            ws.cell(row=start_row + 2, column=3, value=f"EGP {self.stats['avg_price']:,.0f}").font = value_font
            
            ws.cell(row=start_row + 3, column=2, value="Median Price").font = label_font
            ws.cell(row=start_row + 3, column=3, value=f"EGP {self.stats['median_price']:,.0f}").font = value_font
            
            ws.cell(row=start_row + 4, column=2, value="Price Range").font = label_font
            ws.cell(row=start_row + 4, column=3, value=self.stats['price_range']).font = value_font
        
        # Area statistics
        if self.stats.get('avg_area'):
            ws.cell(row=start_row + 5, column=2, value="Average Area").font = label_font
            ws.cell(row=start_row + 5, column=3, value=f"{self.stats['avg_area']:,.0f} sqm").font = value_font
    
    def _add_top_locations_section(self, ws, start_row):
        """Add top locations breakdown"""
        section_font = Font(name='Aptos', size=13, bold=True, color=self.colors['ACCENT_BLUE'])
        
        location_breakdown = self.stats.get('location_breakdown', {})
        if not location_breakdown:
            return
        
        ws.cell(row=start_row, column=2, value="📍 TOP LOCATIONS").font = section_font
        
        # Sort and get top 10
        sorted_locations = sorted(location_breakdown.items(), key=lambda x: x[1], reverse=True)[:10]
        
        header_font = Font(name='Aptos', size=10, bold=True, color=self.colors['DARK_BLUE'])
        data_font = Font(name='Aptos', size=10)
        
        # Headers
        ws.cell(row=start_row + 1, column=2, value="Location").font = header_font
        ws.cell(row=start_row + 1, column=3, value="Count").font = header_font
        
        for i, (location, count) in enumerate(sorted_locations):
            row = start_row + 2 + i
            ws.cell(row=row, column=2, value=location).font = data_font
            ws.cell(row=row, column=3, value=count).font = data_font
    
    def create_listings_sheet(self):
        """Create the main listings data sheet"""
        print_info("Creating listings sheet...")
        
        ws = self.wb.active
        ws.title = "🏠 Property Listings"
        
        # Write headers
        for col_num, header in enumerate(EXCEL_HEADERS, 1):
            cell = ws.cell(row=1, column=col_num)
            cell.value = header
            cell.fill = self.header_fill
            cell.font = self.header_font
            cell.alignment = self.header_alignment
            cell.border = self.header_border
        
        # Write data
        for idx, listing in enumerate(self.listings, 1):
            row = idx + 1
            fill = self.alt_fill_1 if idx % 2 != 0 else self.alt_fill_2
            url = listing.get('url', 'N/A')
            
            row_data = [
                idx,
                listing.get('title', 'N/A'),
                listing.get('price', 0),
                listing.get('bedrooms', 'N/A'),
                listing.get('bathrooms', 'N/A'),
                listing.get('area', 'N/A'),
                listing.get('location', 'N/A'),
                listing.get('posted_date', 'N/A'),
                listing.get('company', 'N/A'),
                listing.get('contact_name', 'N/A'),
                listing.get('contact_mobile', 'N/A'),
                None  # URL handled separately
            ]
            
            for col_num, value in enumerate(row_data, 1):
                cell = ws.cell(row=row, column=col_num)
                cell.border = self.soft_border
                cell.fill = fill
                
                if col_num == 1:  # Index
                    cell.value = value
                    cell.alignment = self.center_align
                    cell.font = self.data_font_bold
                elif col_num == 2:  # Title
                    cell.value = value
                    cell.alignment = self.left_align
                    cell.font = self.data_font_bold
                elif col_num == 3:  # Price
                    cell.value = value
                    cell.alignment = self.right_align
                    cell.font = self.price_font
                    cell.number_format = '#,##0'
                elif col_num in [4, 5, 6, 8]:  # Beds, Baths, Area, Date
                    cell.value = value
                    cell.alignment = self.center_align
                    cell.font = self.data_font
                elif col_num == 12:  # URL
                    if url and url != 'N/A':
                        cell.hyperlink = url
                        cell.value = 'View Listing'
                        cell.font = self.link_font
                    else:
                        cell.value = 'N/A'
                        cell.font = self.data_font
                    cell.alignment = self.center_align
                else:
                    cell.value = value
                    cell.alignment = self.left_align
                    cell.font = self.data_font
        
        # Set column widths
        for col, width in EXCEL_COLUMN_WIDTHS.items():
            ws.column_dimensions[col].width = width
        
        # Set row heights
        ws.row_dimensions[1].height = EXCEL_HEADER_HEIGHT
        for row in range(2, len(self.listings) + 2):
            ws.row_dimensions[row].height = EXCEL_DATA_ROW_HEIGHT
        
        # Freeze header and add filter
        ws.freeze_panes = 'A2'
        ws.auto_filter.ref = f'A1:L{len(self.listings) + 1}'
    
    def export(self, filename=None):
        """
        Export data to Excel file
        
        Args:
            filename (str): Output filename (optional)
            
        Returns:
            str: Filename of exported file
        """
        if not filename:
            filename = f"dubizzle_listings_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        
        # Create listings sheet first (uses wb.active)
        self.create_listings_sheet()
        # Then create summary sheet (inserts at position 0)
        self.create_summary_sheet()
        
        self.wb.save(filename)
        
        print_success(f"Data exported to: {filename}")
        
        return filename
