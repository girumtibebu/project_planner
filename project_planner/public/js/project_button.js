frappe.ui.form.on("Project", {
	refresh(frm) {
		if (frm.is_new()) return;
		const project = encodeURIComponent(frm.doc.name);
		frm.add_custom_button(
			__("Project Planner"),
			() => (window.location.href = `/project-planner/${project}`),
			__("Planner")
		);
		frm.add_custom_button(
			__("Classic planner"),
			() => window.open(`/planner-classic#/${project}/landing`, "_blank"),
			__("Planner")
		);
	},
});
