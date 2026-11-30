frappe.ui.form.on("Trading Settings", {
	refresh(frm) {
		if (frm.doc.trading_mode === "Live") {
			frm.dashboard.set_headline_alert(__("LIVE mode: real money is at risk."), "red");
		} else {
			frm.dashboard.set_headline_alert(__("Paper mode"), "blue");
		}
		frm.add_custom_button(__("Test Connection"), () => {
			frappe.call({ method: "ai_trader.api.connection_check", freeze: true,
				freeze_message: __("Connecting to IB Gateway...") }).then((r) => {
				const d = r.message;
				const rows = d.summary.map((s) => `<tr><td>${s.tag}</td><td style="text-align:right">${s.value} ${s.currency}</td></tr>`).join("");
				frappe.msgprint({ title: __("Connected ({0})", [d.mode]), indicator: "green",
					message: `<p>${__("Accounts")}: ${d.accounts.join(", ")}</p><table class="table table-condensed">${rows}</table>` });
			});
		}, __("IBKR"));
		frm.add_custom_button(__("Sync Account"), () => {
			frappe.call({ method: "ai_trader.api.sync_account", freeze: true }).then(() => frm.reload_doc());
		}, __("IBKR"));
		frm.add_custom_button(__("Download History"), () => {
			frappe.prompt({ fieldname: "keys", fieldtype: "Data", label: __("Instrument keys (blank = all enabled)") },
				(v) => frappe.call({ method: "ai_trader.api.start_backfill", args: { keys: v.keys || null } })
					.then(() => frappe.show_alert({ message: __("Backfill queued. It runs in the background."), indicator: "blue" })),
				__("Download historical bars"));
		}, __("IBKR"));
		frm.add_custom_button(__("Stored Bars"), () => {
			frappe.call("ai_trader.api.bar_summary").then((r) => {
				const rows = (r.message || []).map((b) => `<tr><td>${b.key}</td><td>${b.bar_size}</td><td style="text-align:right">${b.rows}</td><td>${b.first || ""}</td><td>${b.last || ""}</td></tr>`).join("");
				frappe.msgprint({ title: __("Stored bars"), wide: true, message: rows
					? `<table class="table table-condensed"><tr><th>Key</th><th>Bars</th><th>Rows</th><th>First</th><th>Last</th></tr>${rows}</table>`
					: __("Nothing stored yet.") });
			});
		}, __("IBKR"));
	},
});
