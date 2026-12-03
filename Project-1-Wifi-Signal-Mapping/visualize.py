#!/usr/bin/env python3
"""
Works with wifi_scan_results.csv produced by WiFi_scan.py
Columns expexted: Timestamp, Location, SSID, Signal, Bars, Channel, Security
"""

import sys
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns


# Optional interactive plots
def get_plotly():
	try:
		import plotly.graph_objects as go
		from plotly.subplots import make_subplots
		return go, make_subplots
	except ImportError:
		return None, None
	

def load_and_prepare(filename = "wifi_scan_results.csv"):
	try:
		df = pd.read_csv(filename)
	except FileNotFoundError:
		print(f"[!] No data file found: {filename} ")
		print("   → Run WiFi_scan.py first to collect data.")
		return None

	# Convert Signal to numeric
	df["Signal"] = pd.to_numeric(df["Signal"], errors = "coerce")
	df = df.dropna(subset = ["Signal"]).copy()

	# Parse Timestamp → Date
	if "Timestamp" in df.columns:
		df["Timestamp"] = pd.to_datetime(df["Timestamp"],errors = "coerce")
		df = df.dropna(subset = ["Timestamp"])
		df["Date"] = df["Timestamp"].dt.strftime("%Y-%m-%d")
	else:
		df["Date"] = "unknown"

	# Channel → numeric + Band
	if "Channel" in df.columns:
		df["Channel"] = pd.to_numeric(df["Channel"],errors = "coerce")
		df["Band"] = df["Channel"].apply(
			lambda c: "2.4 GHz" if pd.notna(c) and c <= 14 else
					"5 GHz"   if pd.notna(c) and c > 14 else "Unknown"
		)
	else:
		df["Band"] = "Unknown"
	
	# Signal Quality categories
	def quality(s):
		if s >= 70: return "Excellent (>=70%)"
		if s >= 50: return "Good (50-69%)"
		if s >= 30: return "Fair (30-49%)"
		return "Weak (<30%)"
	
	df["Quality"] = df["Signal"].apply(quality)
	return df

def visualize_data(filename = "wifi_scan_results.csv",top_n = 10):
	df = load_and_prepare(filename)
	if df is None or df.empty:
		retrun


	# Average signal strength per SSID
	avg_signal = (
		df.groupby("SSID")["Signal"]
		.mean()
		.sort_values(ascending = False)
		.head(top_n)
	)

	top_ssids = avg_signal.index.tolist()
	df_top = df[df["SSID"].isin(top_ssids)].copy()
	
	unique_dates = sorted(df["Date"].unique())
	multi_date = len(unique_dates) > 1

	print("\n" + "="*70)
	print(" Wi-Fi Signal Visualization ".center(70,"="))
	print("="*70)
	print(f"Records loaded		:	{len(df)}")
	print(f"Unique SSIDs		:	{df['SSID'].nunique()}")
	print(f"Locations		:	{df['Location'].nunique() if 'Location' in df.columns else 0}")
	print(f"Dates			:	{', '.join(unique_dates)}")
	print("="*70)

	print("\n Choose output format :")
	print("	1) PNG (static images)")
	print("	2) HTML (interactive)")
	print("	3) Both")
	choice = input("\n Default: 1 \n Enter 1, 2, or 3 : ").strip() or "1"

	if choice in ("1","3"):
		generate_pngs(df, df_top, avg_signal, top_ssids, unique_dates, multi_date, top_n)
	if choice in ("2","3"):
		generate_html(df, df_top, avg_signal, top_ssids, unique_dates, multi_date, top_n)


# ========================================== [ PNG CHARTS ] ==========================================
def generate_pngs(df, df_top, avg_signal, top_ssids, unique_dates, multi_date, top_n):
	saved = []
	sns.set_theme(style = "whitegrid", palette = "muted")

	# Clean color palette
	box_color = "#5B8FA8"
	strip_color = "#C0392B"
	bar_cmap = plt.cm.Blues
	quality_colors = ["#66BB6A", "#42A5F5", "#FFA726", "#EF5350"]   
#	quality_colors = ["#4CAF50", "#2196F3", "#FF9800", "#F44336"]
	band_colors = ["#3498DB", "#E67E22", "#95A5A6"]

	# 1. Horizontal Box + Strip (Signal Distribution)
	fig, ax = plt.subplots(figsize = (12, max(6.5, len(top_ssids) * 0.58)))
	sns.boxplot(
		data = df_top, y = "SSID", x = "Signal", order = top_ssids,
		fliersize = 0, width = 0.55, ax = ax,
		boxprops = {"alpha": 0.40, "edgecolor": box_color, "facecolor": "#AED6F1"},
		medianprops = {"color": "#922B21", "linewidth": 2.2},
		whiskerprops = {"color": box_color},
		capprops = {"color": box_color},
	)
	sns.stripplot(
		data = df_top, y = "SSID", x = "Signal", order = top_ssids,
		color = strip_color, alpha = 0.50, size = 3.2, jitter = 0.18, ax = ax,
	)
	ax.set_title(f" Wi-Fi Signal Distribution - Top {top_n} SSIDs", fontsize = 14, pad = 12)
	ax.set_xlabel("Signal Strength (%)")
	ax.set_ylabel("")
	ax.set_xlim(0, 105)
	ax.grid(axis = "x", alpha = 0.28)
	sns.despine(left = True)
	fig.tight_layout()
	fig.savefig("signal_distribution.png", dpi = 160, bbox_inches = "tight")
	plt.close(fig)
	saved.append("signal_distribution.png")

	# 2. Average Signal Bar Chart
	fig, ax = plt.subplots(figsize = (12, 6))
	colors = plt.cm.Blues(np.linspace(0.45, 0.9, len(avg_signal)))[::-1]
	avg_signal.plot(kind = "bar", color = colors, edgecolor = "white", width=0.72, ax = ax)
	ax.set_title(f" Average Siganl Strength - Top {top_n} SSIDs", fontsize = 14, pad = 10)
	ax.set_ylabel("Signal Strength (%)")
	ax.set_xlabel("")
	ax.set_xticklabels(ax.get_xticklabels(), rotation = 30, ha = "right")
	ax.set_ylim(0,105)
	ax.grid(axis = "y", alpha = 0.3)
	sns.despine()
	fig.tight_layout()
	fig.savefig("average_signal.png", dpi = 160, bbox_inches = "tight")
	plt.close(fig)
	saved.append("average_signal.png")

	# 3. Signal Quality Categories
	quality_order = ["Excellent (>=70%)", "Good (50-69%)", "Fair (30-49%)", "Weak (<30%)"]
	quality_counts = df["Quality"].value_counts().reindex(quality_order,fill_value = 0)
	fig, ax = plt.subplots(figsize = (9.5, 5.2))
	#quality = ["#2ecc71", "#3498db", "#f39c12", "#e74c3c"]
	quality_counts.plot(kind = "bar", color = quality_colors, edgecolor = "white", width=0.65, ax = ax)
	ax.set_title("Signal Quality Distribution (All Readings)", fontsize = 14, pad =10)
	ax.set_ylabel("Number of Readings")
	ax.set_xlabel("")
	ax.set_xticklabels(ax.get_xticklabels(), rotation = 12, ha = "right")
	ax.grid(axis = "y", alpha = 0.28)
	sns.despine()
	ymax = max(quality_counts) if len(quality_counts) else 1 
	for i, v in enumerate(quality_counts):
		ax.text(i, v + ymax*0.015, str(int(v)), ha = "center", fontweight = "bold", fontsize = 10)
	fig.tight_layout()
	fig.savefig("signal_quality.png", dpi = 160, bbox_inches = "tight")
	plt.close(fig)
	saved.append("signal_quality.png")

	# 4. Channel / Band Analysis
	if "Channel" in df.columns and df["Channel"].notna().any():
		fig, axes = plt.subplots(1, 2, figsize = (13, 5))
		band_counts = df["Band"].value_counts()
		axes[0].pie(
			band_counts, labels = band_counts.index, autopct = "%1.1f%%",
			colors = band_colors[:len(band_counts)], startangle = 90,
			wedgeprops = {"edgecolor": "white", "linewidth": 1.5}
		)
		axes[0].set_title("Band Distribution (2.4 GHz vs 5 GHz)")
		chan_counts = df["Channel"].value_counts().head(12).sort_index()
		axes[1].bar(chan_counts.index.astype(str), chan_counts.values, color = "#1ABC9C", edgecolor = "white")
		axes[1].set_title("Most Crowded Channels (Top 12)")
		axes[1].set_xlabel("Channel")
		axes[1].set_xlabel("Number of Observations")
		axes[1].tick_params(axis = "x", rotation = 45)
		axes[1].grid(axis = "y", alpha = 0.3)
		sns.despine(ax=axes[1])

		fig.tight_layout()
		fig.savefig("channel_analysis.png", dpi = 160, bbox_inches = "tight")
		plt.close(fig)
		saved.append("channel_analysis.png")

	# 5. Location comparision
	if "Location" in df.columns and df["Location"].nunique() > 1:
		loc_avg = df.groupby("Location")["Signal"].mean().sort_values(ascending = False)

		fig, ax = plt.subplots(figsize = (10, 5))
		loc_avg.plot(kind = "bar", color = "#27AE60", edgecolor = "white", width = 0.65, ax = ax)
		ax.set_title("Average Signal Strength by Location", fontsize = 14, pad = 10)
		ax.set_ylabel("Signal Strength (%)")
		ax.set_xlabel("")
		ax.set_xticklabels(ax.get_xticklabels(), rotation = 25, ha = "right")
		ax.set_ylim(0,105)
		ax.grid(axis = "y", alpha = 0.3)
		sns.despine()
		fig.tight_layout()
		fig.savefig("signal_by_locations.png", dpi = 160,bbox_inches = "tight")
		plt.close(fig)
		saved.append("signal_by_locations.png")

	# 6. Multi-date charts
	if multi_date:
		# 6a. Overall average by date
		date_avg = df.groupby("Date")["Signal"].mean().sort_index()
		fig, ax = plt.subplots(figsize = (max(8.5, len(unique_dates)*1.35),2.5))
		date_avg.plot(kind = "bar", color = "#5D6D7E", edgecolor = "white", width = 0.65, ax = ax)
		ax.set_title("Average Signal Strength by Date", fontsize = 14, pad = 10)
		ax.set_ylabel("Signal Strength (%)")
		ax.set_xlabel("")
		ax.set_xticklabels(ax.get_xticklabels(), rotation = 30, ha = "right")
		ax.set_ylim(0,105)
		ax.grid(axis = "y", alpha = 0.3)
		sns.despine()
		fig.tight_layout()
		fig.savefig("signal_by_date.png", dpi = 160, bbox_inches = "tight")
		plt.close(fig)
		saved.append("signal_by_date.png")

		# 6b. Grouped bars: Date x Top SSIDs
		pivot = (
			df_top.groupby(["Date", "SSID"])["Signal"]
			.mean()
			.unstack(fill_value = np.nan)
			.reindex(sorted(df_top["Date"].unique()))
		)
		pivot = pivot[[s for s in top_ssids if s in pivot.columns]]

		fig, ax = plt.subplots(figsize = (max(11.5, len(pivot.index)*1.9),6.8))
		pivot.plot(kind = "bar", ax = ax, width = 0.8, edgecolor = "white", colormap = "tab20")
		ax.set_title(f"Average Signal by Date & SSID (Top {top_n})",fontsize = 14, pad = 10)
		ax.set_ylabel("Signal Strength (%)")
		ax.set_xlabel("")
		ax.set_xticklabels(ax.get_xticklabels(), rotation = 30, ha = "right")
		ax.set_ylim(0,105)
		ax.legend(title = "SSID", fontsize = 7, loc = "upper right", ncol = 2, framealpha = 0.9)
		ax.grid(axis = "y", alpha = 0.3)
		sns.despine()
		fig.tight_layout()
		fig.savefig("signal_by_date_ssid.png", dpi = 160,bbox_inches = "tight")
		plt.close(fig)
		saved.append("signal_by_date_ssid.png")

		# 6c. Trend Lines
		fig, ax = plt.subplots(figsize = (max(10.5, len(pivot.index)*1.4),6.2))
		for ssid in pivot.columns:
			ax.plot(pivot.index, pivot[ssid], marker = "o", markersize = 5, linewidth = 1.8, label = ssid)
		ax.set_title("Signal Trend Over Time (Top {top_n} SSIDs)", fontsize = 14)
		ax.set_ylabel("Signal Strength (%)")
		ax.set_xlabel("Date")
		ax.set_ylim(0,105)
		ax.tick_params(axis = "x", rotation = 30)
		ax.legend(fontsize = 7, loc = "best", ncol = 2, framealpha = 0.9)
		ax.grid(alpha = 0.3)
		sns.despine()
		fig.tight_layout()
		fig.savefig("signal_trend.png", dpi = 160, bbox_inches = "tight")
		plt.close(fig)
		saved.append("signal_trend.png")

	print(f"\n [PNG] Saved {len(saved)} file(s):")
	for f in saved:
		print(f"	✓ {f}")

# ====================================== [ INTERACTIVE HTML ] ====================================== 
def generate_html(df, df_top, avg_signal, top_ssids, unique_dates, multi_date, top_n):
	go, make_subplots = get_plotly()
	if go is None:
		print("\n [HTML] PLotlt not installed. ")
		print("         → pip install plotly")
		return

	rows = 2 if multi_date else 1
	titles = [f"Signal Distribution (Top {top_n} SSIDs)"]
	if multi_date:
		titles.append("Signal Trend Over Time")

	# Dynamic height so SSID labels never overlay
	box_height = max(560, len(top_ssids)*46)
	total_height = box_height + (500 if multi_date else 110)

	fig = make_subplots(
		rows = rows,
		cols = 1,
		subplot_titles = titles,
		vertical_spacing = 0.16 if rows > 1 else 0.06,
		row_heights = [0.62, 0.38] if rows == 2 else [1.0],
	)

	# Soft blue palette for boxs
	box_line = "#2E86AB"
	box_fill = "rgba(46, 134, 171, 0.28)"
	outlier_color = "#C0392B"

	# Horizontal Box plots
	for ssid in top_ssids:
		subset = df_top[df_top["SSID"] == ssid]["Signal"].dropna()
		if subset.empty:
			continue
		
		fig.add_trace(
			go.Box(
				x = subset,
				name = str(ssid),
				orientation = "h",				# only outliers → less clutter
				boxpoints = "outliers",
				jitter = 0.28,
				pointpos = 0,
				marker = dict(color = outlier_color, size = 4.5, opacity = 0.80),
				line = dict(color = box_line, width = 1.6),
				fillcolor = box_fill,
				showlegend = False,				# prevent messy legend
				hovertemplate = (
					"<b>" + str(ssid) + "</b><br>"
					"Signal: %{x:.0f}%<extra></extra>"
				),
			),
			row = 1, col = 1,
		)

	# Trend Lines
	if multi_date:

		# Distinct colors for trend lines
		palette = [
			"#2E86AB", "#E74C3C", "#27AE60", "#8E44AD", "#F39C12",
			"#16A085", "#D35400", "#2980B9", "#C0392B", "#1ABC9C",
			"#9B59B6", "#E67E22", "#3498DB", "#2C3E50", "#7F8C8D"
		]

		pivot = (
			df_top.groupby(["Date", "SSID"])["Signal"]
			.mean()
			.unstack(fill_value = np.nan)
			.reindex(sorted(df_top["Date"].unique()))
		)
		pivot = pivot[[s for s in top_ssids if s in pivot.columns]]
		for i,ssid in enumerate(pivot.columns):
			color = palette[i % len(palette)]
			fig.add_trace(
				go.Scatter(
					x = pivot.index,
					y = pivot[ssid],
					mode = "lines+markers",
					name = str(ssid),
					marker = dict(size = 7, color = color),
					line = dict(width = 2.2, color = color),
					showlegend = True, 
					hovertemplate = (
						"<b>" + str(ssid) + "</b><br>"
						"Date: %{x}<br>"
						"Avg Signal: %{y:.1f}%<extra></extra>"
					),
				),
				row = 2, col = 1,
			)

	fig.update_layout(
		height = total_height,
		title_text = "Wi-Fi Scan Analysis - Interactive",
		title_x = 0.5,
		title_font = dict(size = 18),
		showlegend = multi_date,			# legent only when trend line exist
		legend = dict(
			orientation = "h",
			yanchor = "bottom",
			y = -0.1,
			yref = "container",
			xanchor = "center",
			x = 0.5,
			font = dict(size = 10),
			bgcolor="rgba(255,255,255,0.90)",
			bordercolor="rgba(0,0,0,0.08)",
			borderwidth=1,
		),
		hovermode = "closest",
		template = "plotly_white",
		margin = dict(l = 160, r = 40, t = 90, b = 80),		# larger left margin for SSID names
		paper_bgcolor = "white",
		plot_bgcolor = "white",
	)

	# Axis labels
	fig.update_xaxes(
		title_text = "Signal Strength (%)",
		row =1,
		col =1,
		automargin = True,
		gridcolor = "rgba(0,0,0,0.06)",
	)
	fig.update_yaxes(
		title_text = "",
		row = 1,
		col = 1,
		automargin = True,
	)
	if multi_date:
		fig.update_xaxes(
			title_text = "Date",
			row = 2,
			col = 1,
			gridcolor = "rgba(0,0,0,0.06)"
		)
		fig.update_yaxes(
			title_text = "Avg Signal (%)",
			row = 2,
			col = 1,
			range = [0, 105],
			gridcolor = "rgba(0,0,0,0.06)")

	fig.write_html("wifi_analysis.html", include_plotlyjs = "cdn")
	print("\n [HTML] Saved:")
	print("	✓ wifi_analysis.html  ← open this in any browser")


if __name__ == "__main__":
	n = 10
	if len(sys.argv) > 1:
		try:
			n = int(sys.argv[1])
		except ValueError:
			pass
	visualize_data(top_n = n)
