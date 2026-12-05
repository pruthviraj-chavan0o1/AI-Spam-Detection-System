
import {
  Component,
  OnInit,
  ChangeDetectorRef,
  inject
} from '@angular/core';

import { CommonModule } from '@angular/common';
import { Api } from '../../core/api';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './dashboard.html',
  styleUrl: './dashboard.css'
})
export class Dashboard implements OnInit {

  private api = inject(Api);
  private cdr = inject(ChangeDetectorRef);

  // Backend connection status
  backendStatus = 'Checking...';

  error = '';

  lastResponse = 'Waiting for API response';

  // Dashboard statistics
  totalEmails = 0;

  spamDetected = 0;

  notSpam = 0;

  // Loading and error states
  loadingStats = false;

  statsError = '';

  // Initialize dashboard
  ngOnInit(): void {
    this.checkBackendConnection();
  }

  // Check Flask backend connection
  checkBackendConnection(): void {

    this.backendStatus = 'Checking...';

    this.error = '';

    this.api.checkHealth().subscribe({

      next: (response: any) => {

        console.log('Health response:', response);

        this.lastResponse = JSON.stringify(response);

        // Update backend status
        if (response.status === 'healthy' && response.model_loaded) {

          this.backendStatus = 'Connected';

        } else if (response.status === 'healthy') {

          this.backendStatus = 'Connected, but model is not loaded';

        } else {

          this.backendStatus = 'Responding';

        }

        this.cdr.detectChanges();

      },

      error: (err: any) => {

        console.error('Health API error:', err);

        this.backendStatus = 'Disconnected';

        this.error =
          `API request failed: ${err.status ?? 'unknown'} ` +
          `${err.statusText ?? ''}`;

        this.cdr.detectChanges();

      }

    });

  }

  // Load dashboard statistics
  // Statistics can be updated when the Flask statistics endpoint
  // is implemented and added to the Api service.
  loadDashboardStats(): void {

    this.loadingStats = false;

    this.statsError =
      'Dashboard statistics API is not configured yet.';

    this.cdr.detectChanges();

  }

  // Refresh dashboard
  refreshDashboard(): void {

    this.checkBackendConnection();

  }

}
