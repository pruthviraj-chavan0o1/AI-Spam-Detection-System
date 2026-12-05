
import { Component } from '@angular/core';

@Component({
  selector: 'app-connection',
  standalone: true,
  imports: [],
  templateUrl: './connection.html',
  styleUrl: './connection.css'
})
export class Connection {

  isConnecting = false;

  // Flask backend URL
  private readonly API_URL = 'http://127.0.0.1:5000';

  connectGmail(): void {

    if (this.isConnecting) {
      return;
    }

    this.isConnecting = true;

    // Start Google OAuth authentication
    // Use 127.0.0.1 consistently with AuthService
    window.location.assign(
      `${this.API_URL}/api/gmail/connect`
    );
  }

}

