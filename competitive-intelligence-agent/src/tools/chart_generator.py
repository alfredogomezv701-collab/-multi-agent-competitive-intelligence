"""Chart generation utilities using matplotlib"""

import matplotlib
matplotlib.use('Agg')  # Use non-GUI backend for thread safety
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional
from src.observability import logger
from src.config import config


class ChartGenerator:
    """Generate professional charts for competitive intelligence reports"""

    def __init__(self, output_dir: str = None):
        self.output_dir = Path(output_dir or config.OUTPUT_DIR)
        self.output_dir.mkdir(exist_ok=True, parents=True)

        # Set matplotlib style
        plt.style.use('seaborn-v0_8-darkgrid')

    def generate_bar_chart(
        self,
        data: Dict[str, float],
        title: str,
        ylabel: str,
        filename: str,
        xlabel: str = "Companies"
    ) -> Optional[str]:
        """Generate bar chart comparing values across companies

        Args:
            data: Dictionary mapping company names to values
            title: Chart title
            ylabel: Y-axis label
            filename: Output filename (relative to output_dir)
            xlabel: X-axis label

        Returns:
            Path to saved chart, or None if generation failed
        """
        try:
            logger.info(f"Generating bar chart: {title}")

            fig, ax = plt.subplots(figsize=(12, 7))

            companies = list(data.keys())
            values = list(data.values())

            # Create bars with gradient colors
            colors = plt.cm.Blues(np.linspace(0.4, 0.8, len(companies)))
            bars = ax.bar(companies, values, color=colors, alpha=0.8, edgecolor='black', linewidth=1.2)

            # Add value labels on top of bars
            for bar in bars:
                height = bar.get_height()
                ax.text(
                    bar.get_x() + bar.get_width() / 2.,
                    height,
                    f'{height:.1f}',
                    ha='center',
                    va='bottom',
                    fontsize=10,
                    fontweight='bold'
                )

            # Styling
            ax.set_title(title, fontsize=16, fontweight='bold', pad=20)
            ax.set_ylabel(ylabel, fontsize=12, fontweight='bold')
            ax.set_xlabel(xlabel, fontsize=12, fontweight='bold')
            ax.grid(axis='y', alpha=0.3, linestyle='--')
            ax.set_axisbelow(True)

            # Rotate x-axis labels if many companies
            if len(companies) > 4:
                plt.xticks(rotation=45, ha='right')

            plt.tight_layout()

            # Save chart
            filepath = self.output_dir / filename
            filepath.parent.mkdir(exist_ok=True, parents=True)
            plt.savefig(filepath, dpi=300, bbox_inches='tight', facecolor='white')
            plt.close()

            logger.info(f"Bar chart saved: {filepath}")
            return str(filepath)

        except Exception as e:
            logger.error(f"Bar chart generation failed: {e}")
            plt.close()
            return None

    def generate_radar_chart(
        self,
        data: Dict[str, Dict[str, float]],
        title: str,
        filename: str,
        max_value: float = 10.0
    ) -> Optional[str]:
        """Generate radar chart comparing feature scores

        Args:
            data: Dict of {company: {dimension: score}}
            title: Chart title
            filename: Output filename (relative to output_dir)
            max_value: Maximum value for radar chart scale

        Returns:
            Path to saved chart, or None if generation failed
        """
        try:
            logger.info(f"Generating radar chart: {title}")

            # Extract categories and companies
            first_company = next(iter(data.values()))
            categories = list(first_company.keys())
            companies = list(data.keys())

            # Number of variables
            N = len(categories)
            angles = np.linspace(0, 2 * np.pi, N, endpoint=False).tolist()
            angles += angles[:1]  # Complete the circle

            # Create plot
            fig, ax = plt.subplots(figsize=(12, 12), subplot_kw=dict(projection='polar'))

            # Color palette
            colors = plt.cm.Set2(np.linspace(0, 1, len(companies)))

            # Plot each company
            for idx, company in enumerate(companies):
                values = [data[company].get(cat, 0) for cat in categories]
                values += values[:1]  # Complete the circle

                ax.plot(
                    angles,
                    values,
                    'o-',
                    linewidth=2.5,
                    label=company,
                    color=colors[idx],
                    markersize=8
                )
                ax.fill(angles, values, alpha=0.15, color=colors[idx])

            # Customize chart
            ax.set_xticks(angles[:-1])
            ax.set_xticklabels(categories, fontsize=11)
            ax.set_ylim(0, max_value)
            ax.set_title(title, fontsize=16, fontweight='bold', pad=30)
            ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1), fontsize=11)
            ax.grid(True, linestyle='--', alpha=0.7)

            # Add radial labels
            ax.set_yticks(np.arange(0, max_value + 1, 2))
            ax.set_yticklabels([f'{i}' for i in range(0, int(max_value) + 1, 2)], fontsize=9)

            plt.tight_layout()

            # Save chart
            filepath = self.output_dir / filename
            filepath.parent.mkdir(exist_ok=True, parents=True)
            plt.savefig(filepath, dpi=300, bbox_inches='tight', facecolor='white')
            plt.close()

            logger.info(f"Radar chart saved: {filepath}")
            return str(filepath)

        except Exception as e:
            logger.error(f"Radar chart generation failed: {e}")
            plt.close()
            return None

    def generate_scatter_plot(
        self,
        data: Dict[str, Dict[str, float]],
        title: str,
        filename: str,
        x_axis: str,
        y_axis: str
    ) -> Optional[str]:
        """Generate scatter plot for market positioning

        Args:
            data: Dict of {company: {dimension: value}}
            title: Chart title
            filename: Output filename
            x_axis: X-axis dimension name
            y_axis: Y-axis dimension name

        Returns:
            Path to saved chart, or None if generation failed
        """
        try:
            logger.info(f"Generating scatter plot: {title}")

            fig, ax = plt.subplots(figsize=(12, 8))

            companies = list(data.keys())
            x_values = [data[c].get(x_axis, 0) for c in companies]
            y_values = [data[c].get(y_axis, 0) for c in companies]

            # Create scatter plot
            colors = plt.cm.viridis(np.linspace(0, 1, len(companies)))
            ax.scatter(x_values, y_values, s=300, c=colors, alpha=0.6, edgecolors='black', linewidth=2)

            # Add company labels
            for i, company in enumerate(companies):
                ax.annotate(
                    company,
                    (x_values[i], y_values[i]),
                    xytext=(10, 10),
                    textcoords='offset points',
                    fontsize=11,
                    fontweight='bold',
                    bbox=dict(boxstyle='round,pad=0.5', facecolor='white', alpha=0.7)
                )

            # Styling
            ax.set_title(title, fontsize=16, fontweight='bold', pad=20)
            ax.set_xlabel(x_axis.replace('_', ' ').title(), fontsize=12, fontweight='bold')
            ax.set_ylabel(y_axis.replace('_', ' ').title(), fontsize=12, fontweight='bold')
            ax.grid(True, alpha=0.3, linestyle='--')
            ax.set_axisbelow(True)

            plt.tight_layout()

            # Save chart
            filepath = self.output_dir / filename
            filepath.parent.mkdir(exist_ok=True, parents=True)
            plt.savefig(filepath, dpi=300, bbox_inches='tight', facecolor='white')
            plt.close()

            logger.info(f"Scatter plot saved: {filepath}")
            return str(filepath)

        except Exception as e:
            logger.error(f"Scatter plot generation failed: {e}")
            plt.close()
            return None


# Singleton instance
chart_generator = ChartGenerator()


if __name__ == "__main__":
    # Test chart generation
    print("Testing chart generator...")

    # Test bar chart
    pricing_data = {
        "Company A": 39,
        "Company B": 49,
        "Company C": 29,
        "Company D": 59
    }

    bar_path = chart_generator.generate_bar_chart(
        data=pricing_data,
        title="Pricing Comparison",
        ylabel="Price ($/month)",
        filename="test_bar_chart.png"
    )
    print(f"Bar chart: {bar_path}")

    # Test radar chart
    feature_data = {
        "Company A": {
            "agent_framework": 9,
            "observability": 8,
            "deployment": 7,
            "integrations": 9,
            "documentation": 8
        },
        "Company B": {
            "agent_framework": 7,
            "observability": 9,
            "deployment": 8,
            "integrations": 7,
            "documentation": 9
        }
    }

    radar_path = chart_generator.generate_radar_chart(
        data=feature_data,
        title="Feature Comparison",
        filename="test_radar_chart.png"
    )
    print(f"Radar chart: {radar_path}")

    print("\nCharts generated successfully!")
