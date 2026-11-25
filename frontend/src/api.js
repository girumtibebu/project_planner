import { call } from 'frappe-ui'

const P = 'project_planner.planner.api.'
const PARTS = 'project_planner.planner.parts.'
const BOARDS = 'project_planner.planner.boards.'
const LIB = 'project_planner.planner.library.'
const SHARE = 'project_planner.planner.share.'
const DATASHEETS = 'project_planner.planner.datasheets.'
const SCHEDULE = 'project_planner.planner.schedule.'
const json = (value) => (value == null ? undefined : JSON.stringify(value))

export const api = {
  schedule: (project) => call(SCHEDULE + 'get_schedule', { project }),
  saveSchedule: (project, data) =>
    call(SCHEDULE + 'save_schedule', {
      project,
      time: json(data.time),
      equipment: json(data.equipment),
      note: data.note,
      title: data.title,
      location: data.location,
      on: data.on ? 1 : 0,
    }),
  sendSchedule: (project) => call(SCHEDULE + 'send_schedule', { project }),
  eventActivities: () => call('frappe.client.get_list', { doctype: 'Event Activity', fields: ['name'], order_by: 'name asc', limit_page_length: 500 }),
  equipmentBundles: () => call('frappe.client.get_list', { doctype: 'Equipment Bundle', fields: ['name'], order_by: 'name asc', limit_page_length: 500 }),
  users: () => call('frappe.client.get_list', { doctype: 'User', fields: ['name'], filters: [['enabled', '=', 1]], order_by: 'name asc', limit_page_length: 500 }),
  datasheets: (project) => call(DATASHEETS + 'list_datasheets', { project }),
  datasheetRows: (name) => call(DATASHEETS + 'datasheet_rows', { name }),
  createDatasheet: (args) => call(DATASHEETS + 'create_datasheet', args),
  createDatasheetFromTemplate: (project, template) => call(DATASHEETS + 'create_from_template', { project, template }),
  projects: (search) =>
    call('frappe.client.get_list', {
      doctype: 'Project',
      fields: ['name', 'project_name', 'status', 'ep_key', 'expected_start_date', 'expected_end_date', 'percent_complete', 'modified'],
      filters: search ? [['project_name', 'like', `%${search}%`]] : [],
      order_by: 'modified desc',
      limit_page_length: 50,
    }),
  project: (project) => call(P + 'get_project', { project }),
  home: () => call(P + 'get_home'),
  projectsPage: (args) => call(P + 'list_projects', args),
  completeItem: (name) => call(P + 'complete_item', { name }),
  items: (project, filters, orderBy) => call(P + 'list_items', { project, filters: json(filters), order_by: orderBy }),
  item: (name) => call(P + 'get_item', { name }),
  createItem: (project, data) => call(P + 'create_item', { project, data: json(data) }),
  updateItem: (name, data) => call(P + 'update_item', { name, data: json(data) }),
  bulkUpdate: (names, data) => call(P + 'bulk_update', { names: json(names), data: json(data) }),
  reorder: (names) => call(P + 'reorder', { names: json(names) }),
  deleteItem: (name) => call(P + 'delete_item', { name }),
  comment: (name, content) => call(P + 'add_comment', { name, content }),
  saveView: (data) => call(P + 'save_view', { data: json(data) }),
  poll: (project, scopes, edited) => call('project_planner.planner.live.poll', { project, scopes, edited }),
  deleteCategory: (name) => call(P + 'delete_category', { name }),
  pageTemplates: () => call(P + 'page_templates'),
  createPage: (values) => call(P + 'create_page', values),

  clashes: (project) => call('project_planner.planner.clashes.get_clashes', { project }),

  newProjectOptions: () => call(PARTS + 'new_project_options'),
  searchSalesOrders: (txt) => call(PARTS + 'search_sales_orders', { txt }),
  createProject: (data, template) => call(PARTS + 'create_project', { data: json(data), template }),
  addPart: (project, part) => call(PARTS + 'add_part', { project, part }),
  listTemplates: (project) => call(PARTS + 'list_templates', { project }),
  itemOptions: (args) => call(PARTS + 'item_options', args),
  salesOrderItems: (owner) => call(PARTS + 'sales_order_items', owner),
  loadSalesOrderItems: (owner, items) => call(PARTS + 'load_sales_order_items', { ...owner, items: json(items) }),
  createItemList: (project, itemType) => call(P + 'create_item_list', { project, item_type: itemType }),
  library: () => call(LIB + 'get_library'),
  saveCategory: (data) => call(LIB + 'save_page_category', { data: json(data) }),
  deleteCategory: (name) => call(LIB + 'delete_page_category', { name }),
  saveListType: (data) => call(LIB + 'save_list_type', { data: json(data) }),
  deleteListType: (name) => call(LIB + 'delete_list_type', { name }),
  saveListTemplate: (data) => call(LIB + 'save_list_template', { data: json(data) }),
  savePageTemplate: (data) => call(LIB + 'save_page_template', { data: json(data) }),
  deletePageTemplate: (name) => call(LIB + 'delete_page_template', { name }),
  deleteListTemplate: (name) => call(LIB + 'delete_list_template', { name }),
  saveTemplateTags: (tags) => call(LIB + 'save_template_tags', { tags: json(tags) }),
  deleteProjectTemplate: (name) => call(LIB + 'delete_project_template', { name }),
  createList: (project, template, list_type) => call(PARTS + 'create_list', { project, template, list_type }),
  listRequest: (page) => call('project_planner.planner.requests.list_request', { page }),
  sendList: (page) => call('project_planner.planner.requests.send_list', { page }),
  withdrawList: (page) => call('project_planner.planner.requests.withdraw_list', { page }),
  setLineValue: (line, key, value) => call(PARTS + 'set_line_value', { line, key, value }),
  saveAsTemplate: (project, title, description, replace) => call(BOARDS + 'save_as_template', { project, title, description, replace }),
  deleteTemplate: (template) => call(BOARDS + 'delete_template', { template }),
  setupProject: (project, template, blank) => call(BOARDS + 'setup_project', { project, template, blank: blank ? 1 : 0 }),
  resetGroups: (project) => call(BOARDS + 'reset_groups', { project }),
  createShare: (project, kind, pages, allPages, expiresDays) =>
    call(SHARE + 'create_share', { project, kind, pages, all_pages: allPages ? 1 : 0, expires_days: expiresDays }),
  listShares: (project) => call(SHARE + 'list_shares', { project }),
  revokeShare: (name) => call(SHARE + 'revoke_share', { name }),
  setSidebarGroups: (project, groups, placement) => call(BOARDS + 'set_sidebar_groups', { project, groups: json(groups), placement: json(placement) }),
  setSidebarOrder: (project, names) => call(BOARDS + 'set_sidebar_order', { project, names: json(names) }),
  notifyTeam: (project, note, preview) => call('project_planner.planner.notify.notify_team', { project, note, preview: preview ? 1 : 0 }),

  // standard document calls (DocType permissions apply)
  get: (doctype, name) => call('frappe.client.get', { doctype, name }),
  insert: (doc) => call('frappe.client.insert', { doc }),
  setValue: (doctype, name, fieldname, value) =>
    call('frappe.client.set_value', { doctype, name, fieldname: typeof fieldname === 'string' ? fieldname : json(fieldname), value }),
  remove: (doctype, name) => call('frappe.client.delete', { doctype, name }),
  list: (doctype, fields, filters, orderBy = 'creation asc') =>
    call('frappe.client.get_list', { doctype, fields, filters, order_by: orderBy, limit_page_length: 500 }),
}
