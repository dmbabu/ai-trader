frappe.ui.form.on("Risk Profile", {
	refresh(frm) {
		if (frm.doc.trading_halted) {
			frm.dashboard.set_headline_alert(__("Trading is halted: {0}", [frm.doc.halted_reason || ""]), "red");
		}
		frm.add_custom_button(__("Set Limits From Answers"), () => {
			frm.call("apply_questionnaire").then(() => {
				frm.reload_doc();
				frappe.show_alert({ message: __("Limits updated from your answers. Review them below."), indicator: "green" });
			});
		});
	},
});
