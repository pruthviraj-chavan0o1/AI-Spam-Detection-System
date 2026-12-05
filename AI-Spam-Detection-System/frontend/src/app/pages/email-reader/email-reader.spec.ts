import { ComponentFixture, TestBed } from '@angular/core/testing';
import { EmailReader } from './email-reader';

describe('EmailReader', () => {
  let component: EmailReader;
  let fixture: ComponentFixture<EmailReader>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [EmailReader],
    }).compileComponents();

    fixture = TestBed.createComponent(EmailReader);
    component = fixture.componentInstance;
    await fixture.whenStable();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
