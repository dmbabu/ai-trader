frappe.listview_settings["Trade Signal"] = {
	get_indicator(doc) {
		const map = { Proposed: "orange", Approved: "green", Rejected: "red", Expired: "gray", Cancelled: "gray" };
		return [__(doc.status), map[doc.status] || "gray", "status,=," + doc.status];
	},
};
