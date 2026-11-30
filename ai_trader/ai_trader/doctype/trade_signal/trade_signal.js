frappe.ui.form.on("Trade Signal", {
	refresh(frm) {
		const colour = { Passed: "green", Failed: "red", Pending: "orange" }[frm.doc.risk_check];
		if (!frm.is_new() && frm.doc.risk_notes) {
			frm.dashboard.set_headline_alert(`${__("Risk check")}: ${frm.doc.risk_check}. ${frappe.utils.escape_html(frm.doc.risk_notes)}`, colour);
		}
		if (!frm.is_new() && frm.doc.status === "Proposed") {
			if (frm.doc.risk_check === "Passed") {
				frm.add_custom_button(__("Approve"), () => frm.call("approve").then(() => frm.reload_doc())).addClass("btn-primary");
			}
			frm.add_custom_button(__("Reject"), () => frm.call("reject").then(() => frm.reload_doc()));
		}
	},
});
