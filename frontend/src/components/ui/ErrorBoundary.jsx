import { Component } from 'react';
export default class ErrorBoundary extends Component {
  state = { error: false };
  static getDerivedStateFromError() { return { error: true }; }
  render() { return this.state.error ? <main className="fatal-error"><h1>Không thể hiển thị giao diện.</h1><p>Vui lòng tải lại trang để tiếp tục.</p><button className="button primary" onClick={() => location.reload()}>Tải lại trang</button></main> : this.props.children; }
}
